import asyncio
import pytest
from app.core.config import settings
from app.core.orchestrator import orchestrator
from app.graph import build_interview_workflow, route_after_policy
from app.schemas.policy import PolicyDecision


def test_langgraph_workflow_construction():
    compiled = build_interview_workflow()
    nodes = set(compiled.get_graph().nodes.keys())
    assert "evaluate_answer" in nodes
    assert "update_state" in nodes
    assert "decision_policy" in nodes
    assert "generate_next_question" in nodes
    assert "end_interview" in nodes


@pytest.mark.parametrize(
    "action,expected_route",
    [
        ("ASK_NEW_QUESTION", "generate_next_question"),
        ("ASK_FOLLOW_UP", "generate_next_question"),
        ("INCREASE_DIFFICULTY", "generate_next_question"),
        ("DECREASE_DIFFICULTY", "generate_next_question"),
        ("CHANGE_TOPIC", "generate_next_question"),
        ("CLARIFY_QUESTION", "generate_next_question"),
        ("CONTINUE_INTERVIEW", "generate_next_question"),
        ("END_INTERVIEW", "end_interview"),
    ],
)
def test_conditional_routing_all_policy_actions(action, expected_route):
    state = orchestrator.initialize_interview_state(
        session_id="sess_route",
        user_id="user_1",
        job_title="Backend Engineer",
        job_description="Python and FastAPI",
        questions=[
            {
                "question_id": "q_1",
                "turn_index": 1,
                "topic_id": "top_1",
                "topic_name": "APIs",
                "question_text": "What is REST?",
                "difficulty": "medium",
            },
            {
                "question_id": "q_2",
                "turn_index": 2,
                "topic_id": "top_1",
                "topic_name": "APIs",
                "question_text": "What is GraphQL?",
                "difficulty": "medium",
            },
        ],
    )
    decision = PolicyDecision(
        action=action,
        reason="Test routing",
        target_topic_id="top_1",
        target_topic_name="APIs",
        target_difficulty="medium",
        remaining_quota=1,
    )
    assert route_after_policy({"interview_state": state, "policy_decision": decision}) == expected_route


def test_langgraph_adaptive_turn_and_end_interview(monkeypatch):
    monkeypatch.setattr(settings, "LLM_API_KEY", "")

    questions = [
        {
            "question_id": "q_1",
            "turn_index": 1,
            "topic_id": "top_1",
            "topic_name": "APIs",
            "question_text": "Explain RESTful APIs.",
            "difficulty": "medium",
        },
        {
            "question_id": "q_2",
            "turn_index": 2,
            "topic_id": "top_1",
            "topic_name": "APIs",
            "question_text": "Explain idempotency in HTTP.",
            "difficulty": "medium",
        },
    ]
    state = orchestrator.initialize_interview_state(
        session_id="sess_graph_1",
        user_id="user_1",
        job_title="Backend Engineer",
        job_description="FastAPI and REST",
        questions=questions,
    )

    # Turn 1: should evaluate, update state, decide policy, and generate next question
    result_1 = asyncio.run(
        orchestrator.run_adaptive_turn_graph(
            interview_state=state,
            active_question=questions[0],
            candidate_answer="REST uses stateless HTTP methods like GET, POST, PUT, and DELETE.",
            modality="text",
            duration_seconds=30,
        )
    )
    assert result_1["evaluation"] is not None
    assert result_1["evaluation"].overall_turn_score > 0.0
    assert result_1["policy_decision"].action != "END_INTERVIEW"
    assert result_1["next_question"] is not None

    # Turn 2 (final turn): should route to end_interview
    state_after_1 = result_1["interview_state"]
    result_2 = asyncio.run(
        orchestrator.run_adaptive_turn_graph(
            interview_state=state_after_1,
            active_question=questions[1],
            candidate_answer="Idempotency means repeating the same request produces the same state.",
            modality="text",
            duration_seconds=25,
        )
    )
    assert result_2["interview_state"].is_completed is True
    assert result_2["policy_decision"].action == "END_INTERVIEW"
    assert result_2["next_question"] is None


def test_service_submit_answer_invokes_langgraph_and_ends_interview(client, monkeypatch):
    import uuid
    monkeypatch.setattr(settings, "LLM_API_KEY", "")

    graph_calls = []
    original_run_graph = orchestrator.run_adaptive_turn_graph

    async def spy_run_graph(*args, **kwargs):
        graph_calls.append(kwargs.get("candidate_answer"))
        return await original_run_graph(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "run_adaptive_turn_graph", spy_run_graph)

    email = f"graph_svc_{uuid.uuid4().hex[:8]}@example.com"
    reg_resp = client.post(
        "/api/auth/register",
        json={"email": email, "password": "TestPassword123!", "name": "Graph Tester"},
    )
    assert reg_resp.status_code == 201
    headers = {"Authorization": f"Bearer {reg_resp.json()['access_token']}"}

    start_resp = client.post(
        "/api/interviews/start",
        json={
            "job_title": "Backend Engineer",
            "job_description": "Python FastAPI and MongoDB",
            "target_question_count": 2,
        },
        headers=headers,
    )
    assert start_resp.status_code == 201
    session_id = start_resp.json()["session_id"]

    # Turn 1
    q1 = client.get(f"/api/interviews/{session_id}/current-question", headers=headers).json()
    sub1 = client.post(
        f"/api/interviews/{session_id}/submit-answer",
        json={
            "question_id": q1["question_id"],
            "answer_text": "FastAPI uses async I/O and Pydantic for fast, validated APIs.",
            "modality": "text",
            "duration_seconds": 20,
        },
        headers=headers,
    )
    assert sub1.status_code == 200
    d1 = sub1.json()
    assert d1["is_completed"] is False
    assert d1["next_question"] is not None
    assert len(graph_calls) == 1

    # Turn 2 (final turn -> END_INTERVIEW)
    q2 = client.get(f"/api/interviews/{session_id}/current-question", headers=headers).json()
    sub2 = client.post(
        f"/api/interviews/{session_id}/submit-answer",
        json={
            "question_id": q2["question_id"],
            "answer_text": "MongoDB indexes speed up queries by avoiding full collection scans.",
            "modality": "text",
            "duration_seconds": 20,
        },
        headers=headers,
    )
    assert sub2.status_code == 200
    d2 = sub2.json()
    assert d2["is_completed"] is True
    assert d2["status"] == "completed"
    assert d2["action_decided"] == "END_INTERVIEW"
    assert d2["next_question"] is None
    assert len(graph_calls) == 2
