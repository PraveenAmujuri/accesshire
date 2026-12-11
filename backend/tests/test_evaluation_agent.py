import asyncio
import uuid
import pytest
from app.agents.evaluation_agent import AnswerEvaluationAgent
from app.schemas.evaluation import AnswerEvaluationSchema
from app.core.config import settings


def test_heuristic_evaluation_scoring_and_conversion():
    schema = AnswerEvaluationAgent.heuristic_evaluate(
        question_text="Explain how a hash table handles collisions and its time complexity.",
        candidate_answer=(
            "A hash table handles collisions using chaining with linked lists or open addressing "
            "such as linear probing. Average lookup and insertion time complexity is O(1), "
            "because the hash function distributes keys evenly, though worst-case is O(n)."
        ),
        reference_context="Hash tables use chaining or open addressing for collisions with O(1) average complexity.",
        difficulty="medium",
        topic_name="Data Structures",
    )

    assert isinstance(schema, AnswerEvaluationSchema)
    assert schema.evaluation_source == "heuristic_fallback"
    assert 0.0 <= schema.technical_correctness_score <= 100.0
    assert 0.0 <= schema.relevance_score <= 100.0
    assert 0.0 <= schema.depth_score <= 100.0
    assert 0.0 <= schema.conceptual_understanding_score <= 100.0
    assert 0.0 <= schema.overall_score <= 100.0
    assert schema.overall_score >= 60.0
    assert len(schema.actionable_feedback) >= 1

    turn_eval = schema.to_turn_evaluation()
    assert turn_eval.overall_turn_score == round(schema.overall_score, 2)
    assert turn_eval.technical_accuracy_score == round(schema.technical_correctness_score, 2)
    assert turn_eval.relevance_score == round(schema.relevance_score, 2)
    assert turn_eval.depth_score == round(schema.depth_score, 2)


def test_accessibility_disfluencies_not_penalized():
    clean_answer = (
        "A hash table handles collisions using chaining or open addressing. "
        "Average lookup complexity is O(1) because keys are distributed across buckets."
    )
    disfluent_answer = (
        "Um, a h-h-hash table handles, like, collisions... [pause] using uh chaining "
        "or open open addressing. You know, average lookup complexity is O(1) "
        "because, basically, keys are distributed across buckets."
    )

    clean_eval = AnswerEvaluationAgent.heuristic_evaluate(
        question_text="Explain how a hash table handles collisions.",
        candidate_answer=clean_answer,
        reference_context="Chaining and open addressing handle hash table collisions in O(1) average time.",
        topic_name="Data Structures",
    )
    disfluent_eval = AnswerEvaluationAgent.heuristic_evaluate(
        question_text="Explain how a hash table handles collisions.",
        candidate_answer=disfluent_answer,
        reference_context="Chaining and open addressing handle hash table collisions in O(1) average time.",
        topic_name="Data Structures",
    )

    assert disfluent_eval.overall_score >= clean_eval.overall_score
    assert disfluent_eval.technical_correctness_score == clean_eval.technical_correctness_score


def test_evaluate_falls_back_without_api_key(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    result = asyncio.run(
        AnswerEvaluationAgent.evaluate(
            question_text="What is REST?",
            candidate_answer="REST is an architectural style using stateless HTTP methods like GET and POST.",
        )
    )
    assert result["source"] == "heuristic_fallback"
    assert isinstance(result["evaluation"], AnswerEvaluationSchema)
    assert result["evaluation"].overall_score > 0.0


def test_submit_answer_integrates_agent_5(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")

    email = f"eval_test_{uuid.uuid4().hex[:8]}@example.com"
    reg_resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "TestPassword123!", "name": "Eval Tester"},
    )
    assert reg_resp.status_code == 201
    token = reg_resp.json()["access_token"]
    auth_headers = {"Authorization": f"Bearer {token}"}

    start_resp = client.post(
        "/api/interviews/start",
        json={
            "job_title": "Backend Engineer",
            "job_description": "Build scalable Python APIs with FastAPI and MongoDB.",
            "question_count": 3,
        },
        headers=auth_headers,
    )
    assert start_resp.status_code == 201
    session_id = start_resp.json()["session_id"]

    q_resp = client.get(f"/api/interviews/{session_id}/current-question", headers=auth_headers)
    assert q_resp.status_code == 200
    question_id = q_resp.json()["question_id"]

    submit_resp = client.post(
        f"/api/interviews/{session_id}/submit-answer",
        json={
            "question_id": question_id,
            "answer_text": (
                "FastAPI uses async I/O and Pydantic validation to handle concurrent requests "
                "efficiently, while MongoDB indexes reduce query latency."
            ),
            "modality": "text",
            "duration_seconds": 45,
        },
        headers=auth_headers,
    )
    assert submit_resp.status_code == 200
    data = submit_resp.json()
    assert data["action_decided"] is not None
    assert "turn score:" in data["action_reason"].lower()
