import asyncio
import uuid
from app.agents.skill_gap_learning_agent import SkillGapLearningAgent
from app.core.config import settings
from app.core.orchestrator import orchestrator
from app.schemas.skill_gap import SkillGapLearningSchema


def test_skill_gap_prioritization_and_insufficient_evidence():
    questions = [
        {
            "turn_index": 1,
            "topic_name": "Databases",
            "status": "answered",
            "evaluation": {"overall_turn_score": 38.0, "feedback_notes": ["Missing index trade-offs."]},
        },
        {
            "turn_index": 2,
            "topic_name": "APIs",
            "status": "answered",
            "evaluation": {"overall_turn_score": 62.0, "feedback_notes": ["Expand on idempotency."]},
        },
        {
            "turn_index": 3,
            "topic_name": "Caching",
            "status": "pending",
        },
    ]
    plan = SkillGapLearningAgent.heuristic_analyze(job_title="Backend Engineer", questions=questions)
    assert isinstance(plan, SkillGapLearningSchema)
    assert plan.analysis_source == "heuristic_fallback"
    assert len(plan.identified_gaps) == 2
    assert plan.identified_gaps[0].related_topic == "Databases"
    assert plan.identified_gaps[0].severity == "high"
    assert plan.identified_gaps[0].priority_rank == 1
    assert plan.identified_gaps[1].related_topic == "APIs"
    assert plan.identified_gaps[1].severity == "medium"
    assert any("Caching" in area for area in plan.insufficient_evidence_areas)


def test_skill_gap_handles_no_evaluations():
    plan = SkillGapLearningAgent.heuristic_analyze(
        job_title="Backend Engineer",
        questions=[{"turn_index": 1, "topic_name": "APIs", "status": "pending"}],
    )
    assert plan.identified_gaps == []
    assert len(plan.insufficient_evidence_areas) == 1


def test_orchestrator_run_skill_gap_analysis_fallback(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    plan = asyncio.run(
        orchestrator.run_skill_gap_analysis(
            job_title="Backend Engineer",
            questions=[
                {
                    "turn_index": 1,
                    "topic_name": "APIs",
                    "status": "answered",
                    "evaluation": {"overall_turn_score": 50.0, "feedback_notes": ["Needs depth."]},
                }
            ],
            feedback=None,
        )
    )
    assert isinstance(plan, SkillGapLearningSchema)
    assert plan.analysis_source == "heuristic_fallback"
    assert len(plan.identified_gaps) == 1


def test_report_persists_and_reuses_skill_gap_plan(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")

    email = f"sg_test_{uuid.uuid4().hex[:8]}@example.com"
    reg_resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "TestPassword123!", "name": "SkillGap Tester"},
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

    # Incomplete session before any answer
    r0 = client.get(f"/api/reports/{session_id}", headers=headers)
    assert r0.status_code == 200
    assert r0.json()["skill_gap_plan"] is not None
    assert r0.json()["skill_gap_plan"]["identified_gaps"] == []

    # Submit answer
    q1 = client.get(f"/api/interviews/{session_id}/current-question", headers=headers).json()
    sub = client.post(
        f"/api/interviews/{session_id}/submit-answer",
        json={
            "question_id": q1["question_id"],
            "answer_text": "FastAPI uses async I/O.",
            "modality": "text",
            "duration_seconds": 15,
        },
        headers=headers,
    )
    assert sub.status_code == 200

    sg_calls = []
    orig_sg = orchestrator.run_skill_gap_analysis

    async def spy_sg(*args, **kwargs):
        sg_calls.append(1)
        return await orig_sg(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "run_skill_gap_analysis", spy_sg)

    r1 = client.get(f"/api/reports/{session_id}", headers=headers)
    assert r1.status_code == 200
    assert r1.json()["feedback"] is not None
    assert r1.json()["skill_gap_plan"] is not None
    assert len(sg_calls) == 1

    # Repeated request reuses stored skill_gap_plan
    r2 = client.get(f"/api/reports/{session_id}", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["skill_gap_plan"] == r1.json()["skill_gap_plan"]
    assert len(sg_calls) == 1
