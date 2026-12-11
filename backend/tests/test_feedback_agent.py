import asyncio
import uuid
from app.agents.feedback_agent import FeedbackAgent
from app.core.config import settings
from app.core.orchestrator import orchestrator
from app.schemas.feedback import InterviewFeedbackSchema


def test_heuristic_feedback_generation_and_accessibility():
    questions = [
        {
            "turn_index": 1,
            "topic_name": "APIs",
            "difficulty": "medium",
            "status": "answered",
            "question_text": "Explain REST.",
            "candidate_answer": "Um, REST uses stateless HTTP methods.",
            "evaluation": {
                "overall_turn_score": 82.0,
                "feedback_notes": ["Good explanation of statelessness."],
                "raw_evaluator_output": {
                    "strengths": ["Clear understanding of HTTP statelessness."],
                    "improvement_areas": [],
                },
            },
        },
        {
            "turn_index": 2,
            "topic_name": "Databases",
            "difficulty": "medium",
            "status": "answered",
            "question_text": "Explain indexing.",
            "candidate_answer": "Indexes speed up reads.",
            "evaluation": {
                "overall_turn_score": 55.0,
                "feedback_notes": ["Expand on B-tree or write trade-offs."],
                "raw_evaluator_output": {
                    "strengths": [],
                    "improvement_areas": ["Explain write amplification trade-offs."],
                },
            },
        },
    ]

    fb = FeedbackAgent.heuristic_feedback(job_title="Backend Engineer", questions=questions)
    assert isinstance(fb, InterviewFeedbackSchema)
    assert fb.feedback_source == "heuristic_fallback"
    assert fb.overall_performance_level == "solid"
    assert fb.average_score == 68.5
    assert len(fb.per_topic_performance) == 2
    assert len(fb.key_strengths) >= 1
    assert len(fb.areas_for_improvement) >= 1
    assert "without penalizing" in fb.communication_and_structure_feedback.lower()


def test_feedback_handles_missing_evaluations_and_incomplete_session():
    fb = FeedbackAgent.heuristic_feedback(
        job_title="Backend Engineer",
        questions=[{"turn_index": 1, "topic_name": "APIs", "status": "pending", "question_text": "Q1"}],
    )
    assert fb.average_score is None
    assert fb.overall_performance_level == "developing"
    assert fb.per_topic_performance == []


def test_orchestrator_run_feedback_generation_fallback(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    fb = asyncio.run(
        orchestrator.run_feedback_generation(
            job_title="Backend Engineer",
            questions=[
                {
                    "turn_index": 1,
                    "topic_name": "APIs",
                    "status": "answered",
                    "question_text": "What is REST?",
                    "candidate_answer": "Stateless HTTP.",
                    "evaluation": {"overall_turn_score": 75.0, "feedback_notes": []},
                }
            ],
        )
    )
    assert isinstance(fb, InterviewFeedbackSchema)
    assert fb.feedback_source == "heuristic_fallback"
    assert fb.average_score == 75.0


def test_report_persists_and_reuses_feedback_without_regenerating(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")

    email = f"fb_test_{uuid.uuid4().hex[:8]}@example.com"
    reg_resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "TestPassword123!", "name": "Feedback Tester"},
    )
    assert reg_resp.status_code == 201
    headers = {"Authorization": f"Bearer {reg_resp.json()['access_token']}"}

    start_resp = client.post(
        "/api/interviews/start",
        json={
            "job_title": "Backend Engineer",
            "job_description": "Python FastAPI and MongoDB",
            "target_question_count": 1,
        },
        headers=headers,
    )
    assert start_resp.status_code == 201
    session_id = start_resp.json()["session_id"]

    # Incomplete session report before any answer
    empty_report = client.get(f"/api/reports/{session_id}", headers=headers)
    assert empty_report.status_code == 200
    assert empty_report.json()["feedback"] is not None
    assert empty_report.json()["feedback"]["average_score"] is None

    # Submit answer
    q1 = client.get(f"/api/interviews/{session_id}/current-question", headers=headers).json()
    sub = client.post(
        f"/api/interviews/{session_id}/submit-answer",
        json={
            "question_id": q1["question_id"],
            "answer_text": "FastAPI uses async I/O and Pydantic validation.",
            "modality": "text",
            "duration_seconds": 20,
        },
        headers=headers,
    )
    assert sub.status_code == 200

    # Spy on orchestrator.run_feedback_generation
    gen_calls = []
    orig_gen = orchestrator.run_feedback_generation

    async def spy_gen(*args, **kwargs):
        gen_calls.append(1)
        return await orig_gen(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "run_feedback_generation", spy_gen)

    # First report request generates and persists feedback
    r1 = client.get(f"/api/reports/{session_id}", headers=headers)
    assert r1.status_code == 200
    assert r1.json()["feedback"] is not None
    assert r1.json()["feedback"]["average_score"] is not None
    assert len(gen_calls) == 1

    # Second report request reuses persisted feedback without regenerating
    r2 = client.get(f"/api/reports/{session_id}", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["feedback"] == r1.json()["feedback"]
    assert len(gen_calls) == 1
