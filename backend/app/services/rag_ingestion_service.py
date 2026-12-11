"""
RAG Dataset Ingestion Service for AccessHire AI
Reads normalized `rag_corpus` records from `processed/`, generates Gemini embeddings
in batches, and performs idempotent upserts into MongoDB Atlas `interview_questions`.
"""

import hashlib
import logging
import math
import os
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from google import genai
from google.genai import types

from app.core.config import settings
from app.schemas.dataset import DatasetQuestionSchema
from app.services.storage_provider import BaseStorageProvider, get_storage_provider

logger = logging.getLogger("accesshire.rag_ingestion")

COLLECTION_NAME = "interview_questions"


def compute_content_hash(record: DatasetQuestionSchema) -> str:
    """Compute a deterministic SHA-256 hash of the embedded question fields."""
    payload = "|".join([
        record.question or "",
        record.answer_or_solution or "",
        record.domain or "",
        record.topic or "",
        record.context or "",
    ])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_embedding_text(record: DatasetQuestionSchema) -> str:
    """Build the canonical text representation used for embedding generation."""
    parts = [
        f"Domain: {record.domain}",
        f"Topic: {record.topic}",
        f"Question: {record.question}",
    ]
    if record.context:
        parts.append(f"Context: {record.context}")
    return "\n".join(parts)


class RAGIngestionService:
    """
    Idempotent ingestion pipeline from processed local JSONs into MongoDB Atlas.
    """

    def __init__(
        self,
        db: Any,
        genai_client: Optional[Any] = None,
        storage: Optional[BaseStorageProvider] = None,
        embedding_model: Optional[str] = None,
        embedding_dimensions: Optional[int] = None,
        batch_size: Optional[int] = None,
    ):
        self.db = db
        self.storage = storage or get_storage_provider(
            settings.DATASET_STORAGE_DIR, settings.STORAGE_BACKEND
        )
        self.embedding_model = embedding_model or settings.GEMINI_EMBEDDING_MODEL
        self.embedding_dimensions = embedding_dimensions or settings.EMBEDDING_DIMENSIONS
        self.batch_size = batch_size or settings.RAG_BATCH_SIZE

        if genai_client is not None:
            self.genai_client = genai_client
        elif settings.LLM_API_KEY:
            self.genai_client = genai.Client(api_key=settings.LLM_API_KEY)
        else:
            self.genai_client = None

    async def ensure_indexes(self) -> None:
        """Create unique index on question_id for idempotent upserts."""
        if self.db is None:
            return
        collection = self.db[COLLECTION_NAME]
        await collection.create_index("question_id", unique=True)

    def load_rag_records(self) -> Tuple[List[DatasetQuestionSchema], int]:
        """
        Read only `processed/` JSON files and validate against DatasetQuestionSchema.
        Strictly excludes `evaluation/` files and any record where split != 'rag_corpus'.
        Returns (valid_rag_records, excluded_or_invalid_count).
        """
        processed_dir = "processed"
        files = self.storage.list_files(processed_dir)
        valid_records: List[DatasetQuestionSchema] = []
        excluded_count = 0

        for filename in sorted(files):
            if not filename.endswith(".json"):
                continue
            rel_path = os.path.join(processed_dir, filename)
            raw_items = self.storage.read_json(rel_path)
            if not isinstance(raw_items, list):
                logger.warning("Skipping %s: expected JSON list.", rel_path)
                continue

            for item in raw_items:
                try:
                    record = DatasetQuestionSchema(**item)
                except Exception as exc:
                    logger.warning("Schema validation failed in %s: %s", filename, exc)
                    excluded_count += 1
                    continue

                if record.split != "rag_corpus":
                    excluded_count += 1
                    continue

                valid_records.append(record)

        return valid_records, excluded_count

    def _generate_embeddings_batch(
        self, texts: List[str], max_retries: int = 3
    ) -> List[List[float]]:
        """Generate embeddings for a batch of texts with retry/backoff on rate limits."""
        if self.genai_client is None:
            raise RuntimeError(
                "Gemini client is not configured. Set LLM_API_KEY in environment."
            )

        last_exc: Optional[Exception] = None
        for attempt in range(1, max_retries + 1):
            try:
                response = self.genai_client.models.embed_content(
                    model=self.embedding_model,
                    contents=texts,
                    config=types.EmbedContentConfig(
                        output_dimensionality=self.embedding_dimensions
                    ),
                )
                raw_embeddings = getattr(response, "embeddings", None) or []
                if len(raw_embeddings) != len(texts):
                    raise ValueError(
                        f"Embedding count mismatch: expected {len(texts)}, got {len(raw_embeddings)}"
                    )
                validated: List[List[float]] = []
                for idx, emb in enumerate(raw_embeddings):
                    vec = list(getattr(emb, "values", []) or [])
                    if len(vec) != self.embedding_dimensions:
                        raise ValueError(
                            f"Embedding dimension mismatch at index {idx}: expected {self.embedding_dimensions}, got {len(vec)}"
                        )
                    clean_vec: List[float] = []
                    for v in vec:
                        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
                            raise ValueError(
                                f"Malformed non-finite or non-numeric embedding value at index {idx}"
                            )
                        clean_vec.append(float(v))
                    validated.append(clean_vec)
                return validated
            except Exception as exc:
                last_exc = exc
                logger.warning(
                    "Embedding batch attempt %d/%d failed: %s",
                    attempt,
                    max_retries,
                    exc,
                )
                if attempt < max_retries:
                    err_str = str(exc)
                    if "429" in err_str or "RESOURCE_EXHAUSTED" in err_str:
                        time.sleep(60)
                    else:
                        time.sleep(min(2 ** attempt, 8))

        raise RuntimeError(f"Embedding batch failed after {max_retries} attempts: {last_exc}")

    async def ingest(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        Run the idempotent ingestion pipeline into `interview_questions`.
        Returns a summary dictionary with imported, updated, skipped, and failed counts.
        """
        records, excluded_count = self.load_rag_records()
        summary: Dict[str, Any] = {
            "total_eligible": len(records),
            "excluded_non_rag": excluded_count,
            "imported": 0,
            "updated": 0,
            "skipped": 0,
            "failed": 0,
            "dry_run": dry_run,
            "embedding_model": self.embedding_model,
            "embedding_dimensions": self.embedding_dimensions,
        }

        if not records:
            return summary

        if not dry_run:
            await self.ensure_indexes()

        collection = self.db[COLLECTION_NAME] if self.db is not None else None

        # Fetch existing metadata for idempotency check
        existing_map: Dict[str, Dict[str, Any]] = {}
        if collection is not None:
            cursor = collection.find(
                {},
                {
                    "question_id": 1,
                    "content_hash": 1,
                    "embedding_model": 1,
                    "embedding_dimensions": 1,
                    "embedding": 1,
                },
            )
            async for doc in cursor:
                existing_map[doc["question_id"]] = doc

        pending_work: List[Tuple[DatasetQuestionSchema, str, bool]] = []
        for record in records:
            c_hash = compute_content_hash(record)
            existing = existing_map.get(record.question_id)

            if existing:
                has_valid_embedding = bool(existing.get("embedding"))
                unchanged = (
                    existing.get("content_hash") == c_hash
                    and existing.get("embedding_model") == self.embedding_model
                    and existing.get("embedding_dimensions") == self.embedding_dimensions
                    and has_valid_embedding
                )
                if unchanged:
                    summary["skipped"] += 1
                    continue
                pending_work.append((record, c_hash, True))
            else:
                pending_work.append((record, c_hash, False))

        if dry_run:
            for _, _, is_update in pending_work:
                if is_update:
                    summary["updated"] += 1
                else:
                    summary["imported"] += 1
            return summary

        # Process in batches so partial failures do not lose completed batches
        for start in range(0, len(pending_work), self.batch_size):
            batch = pending_work[start : start + self.batch_size]
            texts = [build_embedding_text(item[0]) for item in batch]

            try:
                embeddings = self._generate_embeddings_batch(texts)
            except Exception as exc:
                logger.error("Batch starting at %d failed: %s", start, exc)
                summary["failed"] += len(batch)
                continue

            now_iso = datetime.now(timezone.utc).isoformat()
            for (record, c_hash, is_update), vector in zip(batch, embeddings):
                doc = record.model_dump()
                doc.update({
                    "content_hash": c_hash,
                    "embedding": vector,
                    "embedding_model": self.embedding_model,
                    "embedding_dimensions": self.embedding_dimensions,
                    "updated_at": now_iso,
                })
                try:
                    await collection.update_one(
                        {"question_id": record.question_id},
                        {
                            "$set": doc,
                            "$setOnInsert": {"created_at": now_iso},
                        },
                        upsert=True,
                    )
                    if is_update:
                        summary["updated"] += 1
                    else:
                        summary["imported"] += 1
                except Exception as exc:
                    logger.error(
                        "Failed to upsert question_id=%s: %s",
                        record.question_id,
                        exc,
                    )
                    summary["failed"] += 1

        return summary
