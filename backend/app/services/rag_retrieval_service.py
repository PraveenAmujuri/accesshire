"""
MongoDB Atlas Vector Search Retrieval Service for AccessHire AI
Uses `$vectorSearch` on `accesshire_db.interview_questions` with `gemini-embedding-001` (768d)
query embeddings, metadata filtering (domain, topic, difficulty, job_role),
and exclusion of previously asked questions.
"""

import logging
import math
from typing import Any, Dict, List, Optional

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger("accesshire.rag_retrieval")

COLLECTION_NAME = "interview_questions"


class RetrievedQuestion(BaseModel):
    question_id: str
    question: str
    answer_or_solution: Optional[str] = None
    domain: str
    topic: str
    difficulty: Optional[str] = None
    question_type: str = "conceptual_qa"
    source_dataset: str
    source_reference: Optional[str] = None
    license: str
    tags: List[str] = Field(default_factory=list)
    context: Optional[str] = None
    similarity_score: float = 0.0


class RAGRetrievalService:
    """
    Retrieves relevant, non-duplicate interview questions from MongoDB Atlas
    using `$vectorSearch` and metadata pre-filtering.
    """

    def __init__(
        self,
        db: Any,
        genai_client: Optional[Any] = None,
        embedding_model: Optional[str] = None,
        embedding_dimensions: Optional[int] = None,
        index_name: Optional[str] = None,
    ):
        self.db = db
        self.embedding_model = embedding_model or settings.GEMINI_EMBEDDING_MODEL
        self.embedding_dimensions = embedding_dimensions or settings.EMBEDDING_DIMENSIONS
        self.index_name = index_name or settings.VECTOR_SEARCH_INDEX_NAME

        if genai_client is not None:
            self.genai_client = genai_client
        elif settings.LLM_API_KEY:
            self.genai_client = genai.Client(api_key=settings.LLM_API_KEY)
        else:
            self.genai_client = None

    def embed_query(self, query_text: str) -> List[float]:
        """Generate a 768-dimensional query embedding using gemini-embedding-001."""
        if self.genai_client is None:
            raise RuntimeError("Gemini client is not configured for query embedding.")
        resp = self.genai_client.models.embed_content(
            model=self.embedding_model,
            contents=[query_text],
            config=types.EmbedContentConfig(
                output_dimensionality=self.embedding_dimensions
            ),
        )
        vec = list(resp.embeddings[0].values)
        if len(vec) != self.embedding_dimensions or not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
            for v in vec
        ):
            raise ValueError(
                f"Invalid query embedding: expected {self.embedding_dimensions} finite floats."
            )
        return [float(v) for v in vec]

    @staticmethod
    def build_filter(
        domain: Optional[str] = None,
        topic: Optional[str] = None,
        difficulty: Optional[str] = None,
        job_role: Optional[str] = None,
        exclude_question_ids: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Build MongoDB Atlas `$vectorSearch` pre-filter dictionary."""
        clauses: List[Dict[str, Any]] = []
        if domain:
            clauses.append({"domain": {"$eq": domain}})
        if topic:
            clauses.append({"topic": {"$eq": topic}})
        if difficulty:
            clauses.append({"difficulty": {"$eq": difficulty}})
        if job_role:
            clauses.append({"tags": {"$in": [job_role]}})
        if exclude_question_ids:
            clauses.append({"question_id": {"$nin": list(exclude_question_ids)}})

        if not clauses:
            return {}
        if len(clauses) == 1:
            return clauses[0]
        return {"$and": clauses}

    async def retrieve(
        self,
        query_text: str,
        limit: int = 5,
        num_candidates: int = 50,
        domain: Optional[str] = None,
        topic: Optional[str] = None,
        difficulty: Optional[str] = None,
        job_role: Optional[str] = None,
        exclude_question_ids: Optional[List[str]] = None,
    ) -> List[RetrievedQuestion]:
        """
        Execute `$vectorSearch` on `interview_questions`.
        Falls back to metadata-filtered `find()` if `$vectorSearch` index is unavailable.
        """
        if self.db is None:
            logger.warning("RAGRetrievalService: Database unavailable; returning empty list.")
            return []

        collection = self.db[COLLECTION_NAME]
        filter_doc = self.build_filter(
            domain=domain,
            topic=topic,
            difficulty=difficulty,
            job_role=job_role,
            exclude_question_ids=exclude_question_ids,
        )

        # Attempt Atlas $vectorSearch if Gemini query embedding is available
        if self.genai_client is not None:
            try:
                query_vector = self.embed_query(query_text)
                vector_stage: Dict[str, Any] = {
                    "index": self.index_name,
                    "path": "embedding",
                    "queryVector": query_vector,
                    "numCandidates": max(num_candidates, limit * 10),
                    "limit": limit,
                }
                if filter_doc:
                    vector_stage["filter"] = filter_doc

                pipeline = [
                    {"$vectorSearch": vector_stage},
                    {
                        "$project": {
                            "_id": 0,
                            "question_id": 1,
                            "question": 1,
                            "answer_or_solution": 1,
                            "domain": 1,
                            "topic": 1,
                            "difficulty": 1,
                            "question_type": 1,
                            "source_dataset": 1,
                            "source_reference": 1,
                            "license": 1,
                            "tags": 1,
                            "context": 1,
                            "similarity_score": {"$meta": "vectorSearchScore"},
                        }
                    },
                ]
                cursor = collection.aggregate(pipeline)
                docs = await cursor.to_list(length=limit)
                if docs:
                    return [RetrievedQuestion(**d) for d in docs]
            except Exception as exc:
                logger.warning(
                    "Atlas $vectorSearch failed (%s); falling back to metadata query.",
                    exc,
                )

        # Fallback: standard MongoDB metadata-filtered query (no vector index required)
        try:
            projection = {
                "_id": 0,
                "question_id": 1,
                "question": 1,
                "answer_or_solution": 1,
                "domain": 1,
                "topic": 1,
                "difficulty": 1,
                "question_type": 1,
                "source_dataset": 1,
                "source_reference": 1,
                "license": 1,
                "tags": 1,
                "context": 1,
            }
            cursor = collection.find(filter_doc, projection).limit(limit)
            docs = await cursor.to_list(length=limit)
            return [RetrievedQuestion(**d, similarity_score=0.0) for d in docs]
        except Exception as exc:
            logger.error("Fallback metadata retrieval failed: %s", exc)
            return []
