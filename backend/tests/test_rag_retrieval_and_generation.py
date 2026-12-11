"""
Focused Tests for Phase 8B: RAG Retrieval ($vectorSearch) & Question Generation Agent (Agent 4)
"""

import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.agents.question_generation_agent import QuestionGenerationAgent
from app.schemas.policy import PolicyDecision
from app.services.rag_retrieval_service import (
    COLLECTION_NAME,
    RAGRetrievalService,
    RetrievedQuestion,
)
from app.services.state_engine import InterviewStateEngine


def test_build_filter_combines_metadata_and_exclusions():
    filt = RAGRetrievalService.build_filter(
        domain="Databases & SQL",
        topic="SQL",
        difficulty="medium",
        job_role="Backend Developer",
        exclude_question_ids=["q1", "q2"],
    )
    assert "$and" in filt
    clauses = filt["$and"]
    assert {"domain": {"$eq": "Databases & SQL"}} in clauses
    assert {"topic": {"$eq": "SQL"}} in clauses
    assert {"difficulty": {"$eq": "medium"}} in clauses
    assert {"tags": {"$in": ["Backend Developer"]}} in clauses
    assert {"question_id": {"$nin": ["q1", "q2"]}} in clauses


@pytest.mark.anyio
async def test_vector_search_retrieval_and_exclusion():
    sample_doc = {
        "question_id": "spider_train_10",
        "question": "Find all departments with more than 5 employees.",
        "answer_or_solution": "SELECT dept FROM emp GROUP BY dept HAVING COUNT(*) > 5;",
        "domain": "Databases & SQL",
        "topic": "SQL",
        "difficulty": "medium",
        "question_type": "sql_query",
        "source_dataset": "Spider",
        "source_reference": "Yu et al., 2018",
        "license": "CC BY-SA 4.0",
        "tags": ["sql", "Backend Developer"],
        "similarity_score": 0.91,
    }

    mock_cursor = MagicMock()
    async def to_list(length=5):
        return [sample_doc]
    mock_cursor.to_list = to_list

    mock_col = MagicMock()
    mock_col.aggregate.return_value = mock_cursor
    mock_db = {COLLECTION_NAME: mock_col}

    mock_genai = MagicMock()
    mock_genai.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[0.1] * 768)]
    )

    service = RAGRetrievalService(db=mock_db, genai_client=mock_genai, embedding_dimensions=768)
    results = await service.retrieve(
        query_text="SQL group by having",
        limit=3,
        domain="Databases & SQL",
        exclude_question_ids=["spider_train_1"],
    )
    assert len(results) == 1
    assert results[0].question_id == "spider_train_10"
    assert results[0].similarity_score == pytest.approx(0.91)
    assert mock_col.aggregate.called


@pytest.mark.anyio
async def test_retrieval_falls_back_to_metadata_find_when_vector_index_missing():
    sample_doc = {
        "question_id": "mbpp_5",
        "question": "Write a python function to check prime numbers.",
        "answer_or_solution": "def is_prime(n): ...",
        "domain": "Programming Fundamentals",
        "topic": "Python",
        "difficulty": "easy",
        "question_type": "coding_problem",
        "source_dataset": "MBPP",
        "license": "CC-BY-4.0",
        "tags": ["python"],
    }

    mock_find_cursor = MagicMock()
    mock_find_cursor.limit.return_value = mock_find_cursor
    async def to_list(length=5):
        return [sample_doc]
    mock_find_cursor.to_list = to_list

    mock_col = MagicMock()
    mock_col.aggregate.side_effect = RuntimeError("Vector index not found")
    mock_col.find.return_value = mock_find_cursor
    mock_db = {COLLECTION_NAME: mock_col}

    mock_genai = MagicMock()
    mock_genai.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[0.1] * 768)]
    )

    service = RAGRetrievalService(db=mock_db, genai_client=mock_genai, embedding_dimensions=768)
    results = await service.retrieve(query_text="prime numbers", limit=3, difficulty="easy")
    assert len(results) == 1
    assert results[0].question_id == "mbpp_5"
    assert results[0].similarity_score == 0.0


@pytest.mark.anyio
async def test_retrieval_returns_empty_when_db_offline():
    service = RAGRetrievalService(db=None)
    results = await service.retrieve(query_text="anything")
    assert results == []


@pytest.mark.anyio
async def test_question_generation_agent_with_rag_and_fallback():
    state = InterviewStateEngine.initialize_state(
        session_id="sess_gen",
        user_id="user_gen",
        job_title="Backend Developer",
        job_description="Python, FastAPI, SQL",
    )
    decision = PolicyDecision(
        action="ASK_NEW_QUESTION",
        reason="Start assessment",
        target_topic_id="top_sql",
        target_topic_name="SQL Optimization",
        target_difficulty="medium",
        remaining_quota=3,
        is_terminal=False,
    )
    retrieved = [
        RetrievedQuestion(
            question_id="se_dba_101",
            question="How do B-Tree indexes speed up range queries?",
            answer_or_solution="B-Tree indexes store sorted keys...",
            domain="Databases & SQL",
            topic="indexing",
            difficulty="medium",
            source_dataset="Database Administrators SE",
            license="CC BY-SA 4.0",
            similarity_score=0.88,
        )
    ]

    mock_genai = MagicMock()
    mock_genai.models.generate_content.return_value = SimpleNamespace(
        text=json.dumps({
            "question_text": "Explain how B-Tree indexes improve range query performance in PostgreSQL.",
            "simplified_question_text": "How does a B-Tree index make range queries faster?"
        })
    )

    out = await QuestionGenerationAgent.generate(
        state=state, decision=decision, retrieved=retrieved, genai_client=mock_genai
    )
    assert out.generation_mode == "rag_gemini"
    assert "B-Tree" in out.question_text
    assert out.rag_source_ids == ["se_dba_101"]

    # Fallback when Gemini raises
    mock_genai.models.generate_content.side_effect = RuntimeError("API error")
    out_fb = await QuestionGenerationAgent.generate(
        state=state, decision=decision, retrieved=retrieved, genai_client=mock_genai
    )
    assert out_fb.generation_mode == "rag_heuristic_fallback"
    assert out_fb.question_text == "How do B-Tree indexes speed up range queries?"
