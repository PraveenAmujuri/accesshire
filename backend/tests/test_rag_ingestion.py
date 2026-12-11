"""
Unit Tests for Phase 8A: MongoDB Atlas RAG Dataset Ingestion
Uses mocked MongoDB collections and mocked Gemini embedding clients.
Does not touch production Atlas data.
"""

import json
import math
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.rag_ingestion_service import (
    COLLECTION_NAME,
    RAGIngestionService,
    compute_content_hash,
)
from app.services.storage_provider import LocalFileSystemStorageProvider
from app.schemas.dataset import DatasetQuestionSchema


class MockCursor:
    def __init__(self, docs):
        self._docs = list(docs)
        self._idx = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._idx >= len(self._docs):
            raise StopAsyncIteration
        doc = self._docs[self._idx]
        self._idx += 1
        return doc


class MockCollection:
    def __init__(self):
        self.docs = {}
        self.indexes = []
        self.replace_calls = 0

    async def create_index(self, field, unique=False):
        self.indexes.append((field, unique))
        return f"{field}_idx"

    def find(self, query=None, projection=None):
        return MockCursor(self.docs.values())

    async def update_one(self, filt, update, upsert=False):
        self.replace_calls += 1
        qid = filt["question_id"]
        existing = self.docs.get(qid)
        if existing is None:
            if not upsert:
                return SimpleNamespace(acknowledged=True)
            doc = {}
            if "$setOnInsert" in update:
                doc.update(update["$setOnInsert"])
            if "$set" in update:
                doc.update(update["$set"])
            self.docs[qid] = doc
        else:
            if "$set" in update:
                existing.update(update["$set"])
        return SimpleNamespace(acknowledged=True)


class MockDB:
    def __init__(self):
        self.collections = {COLLECTION_NAME: MockCollection()}

    def __getitem__(self, name):
        if name not in self.collections:
            self.collections[name] = MockCollection()
        return self.collections[name]


def _make_sample_record(qid="mbpp_1", question="Write a function to add two numbers.", split="rag_corpus"):
    return {
        "question_id": qid,
        "question": question,
        "answer_or_solution": "def add(a, b): return a + b",
        "domain": "Programming Fundamentals",
        "topic": "Python Basics",
        "difficulty": "easy",
        "question_type": "coding_problem",
        "source_dataset": "MBPP",
        "source_reference": "task_1",
        "license": "CC-BY-4.0",
        "tags": ["python"],
        "split": split,
        "context": None,
        "extra_metadata": {},
    }


def _make_mock_genai(dims=768, fail_on_call=None):
    client = MagicMock()
    call_counter = {"count": 0}

    def embed_content(model, contents, config=None):
        call_counter["count"] += 1
        if fail_on_call and call_counter["count"] == fail_on_call:
            raise RuntimeError("Simulated 429 rate limit")
        embeddings = [SimpleNamespace(values=[0.1] * dims) for _ in contents]
        return SimpleNamespace(embeddings=embeddings)

    client.models.embed_content.side_effect = embed_content
    return client, call_counter


@pytest.mark.anyio
async def test_ingestion_excludes_evaluation_and_invalid_records(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json(
        "processed/sample_rag.json",
        [
            _make_sample_record("mbpp_1", split="rag_corpus"),
            _make_sample_record("mbpp_eval_1", split="evaluation"),
            {"question_id": "broken_record"},  # invalid schema
        ],
    )
    # Evaluation directory file must never be read
    storage.write_json(
        "evaluation/should_not_read.json",
        [_make_sample_record("eval_only_1", split="rag_corpus")],
    )

    db = MockDB()
    genai_client, _ = _make_mock_genai(dims=768)
    service = RAGIngestionService(
        db=db, genai_client=genai_client, storage=storage, embedding_dimensions=768, batch_size=10
    )

    summary = await service.ingest(dry_run=False)
    assert summary["total_eligible"] == 1
    assert summary["excluded_non_rag"] == 2
    assert summary["imported"] == 1
    assert "mbpp_1" in db[COLLECTION_NAME].docs
    assert "mbpp_eval_1" not in db[COLLECTION_NAME].docs
    assert "eval_only_1" not in db[COLLECTION_NAME].docs
    assert ("question_id", True) in db[COLLECTION_NAME].indexes


@pytest.mark.anyio
async def test_ingestion_idempotent_skips_unchanged_and_reembeds_changed(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json("processed/sample_rag.json", [_make_sample_record("mbpp_1")])

    db = MockDB()
    genai_client, calls = _make_mock_genai(dims=768)
    service = RAGIngestionService(
        db=db, genai_client=genai_client, storage=storage, embedding_dimensions=768, batch_size=10
    )

    # First run: imports 1
    s1 = await service.ingest()
    assert s1["imported"] == 1
    assert s1["skipped"] == 0
    assert calls["count"] == 1

    # Second run with identical content: skips without calling Gemini
    s2 = await service.ingest()
    assert s2["imported"] == 0
    assert s2["updated"] == 0
    assert s2["skipped"] == 1
    assert calls["count"] == 1

    # Modify question content -> triggers re-embedding and update
    storage.write_json(
        "processed/sample_rag.json",
        [_make_sample_record("mbpp_1", question="Write a function to multiply two numbers.")],
    )
    s3 = await service.ingest()
    assert s3["updated"] == 1
    assert s3["skipped"] == 0
    assert calls["count"] == 2


@pytest.mark.anyio
async def test_ingestion_partial_batch_failure_preserves_completed_batches(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json(
        "processed/sample_rag.json",
        [
            _make_sample_record("q1"),
            _make_sample_record("q2"),
            _make_sample_record("q3"),
            _make_sample_record("q4"),
        ],
    )

    db = MockDB()
    # Batch size 2 -> 2 batches; fail on the 2nd batch (and its retries)
    client = MagicMock()
    batch_num = {"n": 0}

    def side_effect(model, contents, config=None):
        batch_num["n"] += 1
        if batch_num["n"] >= 2:
            raise RuntimeError("Simulated persistent batch failure")
        return SimpleNamespace(embeddings=[SimpleNamespace(values=[0.2] * 768) for _ in contents])

    client.models.embed_content.side_effect = side_effect
    service = RAGIngestionService(
        db=db, genai_client=client, storage=storage, embedding_dimensions=768, batch_size=2
    )

    summary = await service.ingest()
    assert summary["imported"] == 2
    assert summary["failed"] == 2
    assert "q1" in db[COLLECTION_NAME].docs
    assert "q2" in db[COLLECTION_NAME].docs
    assert "q3" not in db[COLLECTION_NAME].docs


@pytest.mark.anyio
async def test_ingestion_dry_run_does_not_call_gemini_or_write_db(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json("processed/sample_rag.json", [_make_sample_record("q1")])

    db = MockDB()
    genai_client, calls = _make_mock_genai(dims=768)
    service = RAGIngestionService(
        db=db, genai_client=genai_client, storage=storage, embedding_dimensions=768
    )

    summary = await service.ingest(dry_run=True)
    assert summary["dry_run"] is True
    assert summary["imported"] == 1
    assert calls["count"] == 0
    assert len(db[COLLECTION_NAME].docs) == 0


@pytest.mark.anyio
async def test_ingestion_rejects_wrong_embedding_count(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json(
        "processed/sample_rag.json",
        [_make_sample_record("q1"), _make_sample_record("q2")],
    )

    db = MockDB()
    client = MagicMock()
    # Return only 1 embedding for 2 input texts
    client.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[0.1] * 768)]
    )

    service = RAGIngestionService(
        db=db, genai_client=client, storage=storage, embedding_dimensions=768, batch_size=2
    )
    summary = await service.ingest()
    assert summary["imported"] == 0
    assert summary["failed"] == 2
    assert len(db[COLLECTION_NAME].docs) == 0


@pytest.mark.anyio
async def test_ingestion_rejects_incorrect_vector_dimensions(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json("processed/sample_rag.json", [_make_sample_record("q1")])

    db = MockDB()
    client = MagicMock()
    # Return 512 dims instead of 768
    client.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[0.1] * 512)]
    )

    service = RAGIngestionService(
        db=db, genai_client=client, storage=storage, embedding_dimensions=768
    )
    summary = await service.ingest()
    assert summary["imported"] == 0
    assert summary["failed"] == 1
    assert len(db[COLLECTION_NAME].docs) == 0


@pytest.mark.anyio
@pytest.mark.parametrize("bad_val", [math.nan, math.inf, -math.inf])
async def test_ingestion_rejects_nan_and_infinite_values(tmp_path, bad_val):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json("processed/sample_rag.json", [_make_sample_record("q1")])

    db = MockDB()
    client = MagicMock()
    bad_vec = [0.1] * 767 + [bad_val]
    client.models.embed_content.return_value = SimpleNamespace(
        embeddings=[SimpleNamespace(values=bad_vec)]
    )

    service = RAGIngestionService(
        db=db, genai_client=client, storage=storage, embedding_dimensions=768
    )
    summary = await service.ingest()
    assert summary["imported"] == 0
    assert summary["failed"] == 1
    assert len(db[COLLECTION_NAME].docs) == 0


@pytest.mark.anyio
async def test_ingestion_preserves_created_at_and_unrelated_metadata_on_update(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json("processed/sample_rag.json", [_make_sample_record("q1", question="Original?")])

    db = MockDB()
    # Pre-populate document with created_at and custom metadata
    db[COLLECTION_NAME].docs["q1"] = {
        "question_id": "q1",
        "content_hash": "old_hash",
        "embedding_model": "gemini-embedding-001",
        "embedding_dimensions": 768,
        "embedding": [0.5] * 768,
        "created_at": "2026-01-01T00:00:00Z",
        "custom_analytics_tag": "preserve_me",
    }

    genai_client, _ = _make_mock_genai(dims=768)
    service = RAGIngestionService(
        db=db, genai_client=genai_client, storage=storage, embedding_dimensions=768
    )

    summary = await service.ingest()
    assert summary["updated"] == 1
    stored = db[COLLECTION_NAME].docs["q1"]
    assert stored["created_at"] == "2026-01-01T00:00:00Z"
    assert stored["custom_analytics_tag"] == "preserve_me"
    assert stored["question"] == "Original?"
    assert len(stored["embedding"]) == 768


@pytest.mark.anyio
async def test_ingestion_sets_created_at_on_new_insert(tmp_path):
    storage = LocalFileSystemStorageProvider(str(tmp_path))
    storage.write_json("processed/sample_rag.json", [_make_sample_record("q_new")])

    db = MockDB()
    genai_client, _ = _make_mock_genai(dims=768)
    service = RAGIngestionService(
        db=db, genai_client=genai_client, storage=storage, embedding_dimensions=768
    )

    summary = await service.ingest()
    assert summary["imported"] == 1
    stored = db[COLLECTION_NAME].docs["q_new"]
    assert "created_at" in stored and stored["created_at"] is not None
    assert "updated_at" in stored and stored["updated_at"] is not None
