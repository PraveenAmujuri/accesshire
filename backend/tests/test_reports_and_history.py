import uuid
from app.core.config import settings


def _register_user(client, prefix: str) -> dict:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@example.com"
    resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "TestPassword123!", "name": f"{prefix} User"},
    )
    assert resp.status_code == 201
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_complete_report_includes_agents_5_6_7_and_session_history(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    headers_a = _register_user(client, "rep_a")
    headers_b = _register_user(client, "rep_b")

    start_resp = client.post(
        "/api/interviews/start",
        json={
            "job_title": "Backend Engineer",
            "job_description": "Python FastAPI and MongoDB",
            "target_question_count": 1,
        },
        headers=headers_a,
    )
    assert start_resp.status_code == 201
    session_id = start_resp.json()["session_id"]

    # Submit answer
    q1 = client.get(f"/api/interviews/{session_id}/current-question", headers=headers_a).json()
    sub = client.post(
        f"/api/interviews/{session_id}/submit-answer",
        json={
            "question_id": q1["question_id"],
            "answer_text": "FastAPI uses async I/O and Pydantic validation for high-throughput APIs.",
            "modality": "text",
            "duration_seconds": 30,
        },
        headers=headers_a,
    )
    assert sub.status_code == 200
    assert sub.json()["is_completed"] is True

    # Session history listing for User A
    hist_resp = client.get("/api/interviews", headers=headers_a)
    assert hist_resp.status_code == 200
    sessions = hist_resp.json()
    assert any(s["session_id"] == session_id and s["status"] == "completed" for s in sessions)

    # Individual session retrieval
    detail_resp = client.get(f"/api/interviews/{session_id}", headers=headers_a)
    assert detail_resp.status_code == 200
    assert detail_resp.json()["status"] == "completed"

    # Complete report with Agent 5, Agent 6, and Agent 7
    rep_resp = client.get(f"/api/reports/{session_id}", headers=headers_a)
    assert rep_resp.status_code == 200
    rep = rep_resp.json()
    assert rep["session_id"] == session_id
    assert rep["is_completed"] is True
    assert rep["completed_at"] is not None
    assert len(rep["transcript"]) == 1
    assert rep["transcript"][0]["evaluation"] is not None
    assert rep["transcript"][0]["evaluation"]["overall_turn_score"] > 0.0
    assert rep["transcript"][0]["action_decided"] == "END_INTERVIEW"
    assert rep["feedback"] is not None
    assert rep["feedback"]["per_topic_performance"]
    assert rep["skill_gap_plan"] is not None

    # Repeated retrieval returns identical persisted report
    rep_resp_2 = client.get(f"/api/reports/{session_id}", headers=headers_a)
    assert rep_resp_2.status_code == 200
    assert rep_resp_2.json()["feedback"] == rep["feedback"]
    assert rep_resp_2.json()["skill_gap_plan"] == rep["skill_gap_plan"]

    # Ownership & authorization: User B cannot access User A's session or report
    assert client.get(f"/api/interviews/{session_id}", headers=headers_b).status_code == 403
    assert client.get(f"/api/reports/{session_id}", headers=headers_b).status_code == 403


def test_incomplete_session_report_handled_gracefully(client, monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")
    headers = _register_user(client, "rep_inc")

    start_resp = client.post(
        "/api/interviews/start",
        json={
            "job_title": "Data Engineer",
            "job_description": "ETL pipelines and SQL",
            "target_question_count": 2,
        },
        headers=headers,
    )
    assert start_resp.status_code == 201
    session_id = start_resp.json()["session_id"]

    rep_resp = client.get(f"/api/reports/{session_id}", headers=headers)
    assert rep_resp.status_code == 200
    rep = rep_resp.json()
    assert rep["is_completed"] is False
    assert rep["completed_turns"] == 0
    assert rep["transcript"][0]["evaluation"] is None
    assert rep["feedback"]["average_score"] is None
    assert rep["skill_gap_plan"]["identified_gaps"] == []
