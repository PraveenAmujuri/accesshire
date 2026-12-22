from app.services.historical_comparison_service import HistoricalComparisonService


def _make_session(
    session_id: str,
    user_id: str = "u1",
    job_profile_id: str = "jp_1",
    rubric_version: str = "v1",
    status: str = "completed",
    difficulty: str = "medium",
    topic_scores=None,
    created_at: str = "2026-12-20T10:00:00Z",
):
    topic_scores = topic_scores or {"Python": 7.0}
    turns = [
        {"topic_name": topic, "evaluation": {"overall_score": score}}
        for topic, score in topic_scores.items()
    ]
    return {
        "session_id": session_id,
        "user_id": user_id,
        "job_profile_id": job_profile_id,
        "rubric_version": rubric_version,
        "status": status,
        "current_difficulty": difficulty,
        "created_at": created_at,
        "interview_state": {"turns": turns},
    }


def test_two_comparable_sessions_returns_deltas():
    s1 = _make_session("s1", topic_scores={"Python": 6.0, "FastAPI": 5.5}, created_at="2026-12-20T10:00:00Z")
    s2 = _make_session("s2", topic_scores={"Python": 8.0, "FastAPI": 5.5}, created_at="2026-12-21T10:00:00Z")
    res = HistoricalComparisonService.compare_session(s2, [s1, s2])
    assert res["insufficient_evidence"] is False
    assert res["comparable_session_count"] == 2
    assert res["score_delta"] > 0
    assert "Python" in res["improved_topics"]
    assert "FastAPI" in res["persistent_skill_gaps"]


def test_fewer_than_two_sessions_reports_insufficient_evidence():
    s1 = _make_session("s1")
    res = HistoricalComparisonService.compare_session(s1, [s1])
    assert res["insufficient_evidence"] is True
    assert res["comparable_session_count"] == 1


def test_different_job_profiles_never_mixed():
    s_ai = _make_session("s1", job_profile_id="jp_ai", topic_scores={"LLM": 9.0})
    s_fe = _make_session("s2", job_profile_id="jp_fe", topic_scores={"React": 5.0})
    res = HistoricalComparisonService.compare_session(s_fe, [s_ai, s_fe])
    assert res["insufficient_evidence"] is True
    assert res["comparable_session_count"] == 1


def test_different_rubric_versions_excluded():
    s_v1 = _make_session("s1", rubric_version="v1")
    s_v2 = _make_session("s2", rubric_version="v2")
    res = HistoricalComparisonService.compare_session(s_v2, [s_v1, s_v2])
    assert res["insufficient_evidence"] is True


def test_different_difficulties_flagged_fairly():
    s_easy = _make_session("s1", difficulty="easy", topic_scores={"Python": 8.0}, created_at="2026-12-20T10:00:00Z")
    s_hard = _make_session("s2", difficulty="hard", topic_scores={"Python": 7.5}, created_at="2026-12-21T10:00:00Z")
    res = HistoricalComparisonService.compare_session(s_hard, [s_easy, s_hard])
    assert res["insufficient_evidence"] is False
    assert res["difficulty_changed"] is True
    assert "hard" in res["fairness_note"].lower()


def test_missing_evaluation_data_excluded():
    s_empty = {"session_id": "s0", "user_id": "u1", "job_profile_id": "jp_1", "rubric_version": "v1", "status": "completed", "interview_state": {"turns": []}}
    s_valid = _make_session("s1")
    res = HistoricalComparisonService.compare_session(s_valid, [s_empty, s_valid])
    assert res["insufficient_evidence"] is True


def test_job_profile_progress_ownership_enforced(client):
    reg_a = client.post("/api/auth/register", json={"name": "A", "email": "prog_a@example.com", "password": "password123"})
    token_a = reg_a.json()["access_token"]
    reg_b = client.post("/api/auth/register", json={"name": "B", "email": "prog_b@example.com", "password": "password123"})
    token_b = reg_b.json()["access_token"]

    jp = client.post("/api/job-profiles", headers={"Authorization": f"Bearer {token_a}"}, json={"job_title": "AI Engineer"}).json()
    pid = jp["profile_id"]

    ok_res = client.get(f"/api/job-profiles/{pid}/progress", headers={"Authorization": f"Bearer {token_a}"})
    assert ok_res.status_code == 200
    assert ok_res.json()["job_profile_id"] == pid

    forb_res = client.get(f"/api/job-profiles/{pid}/progress", headers={"Authorization": f"Bearer {token_b}"})
    assert forb_res.status_code == 403
