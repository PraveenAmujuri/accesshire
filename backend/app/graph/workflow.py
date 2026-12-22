import logging
from typing import Any, Dict, Literal
from langgraph.graph import END, StateGraph
from app.graph.state import InterviewWorkflowState
from app.schemas.policy import PolicyDecision

logger = logging.getLogger("accesshire.graph.workflow")

_NEXT_QUESTION_ACTIONS = {
    "ASK_NEW_QUESTION",
    "ASK_FOLLOW_UP",
    "INCREASE_DIFFICULTY",
    "DECREASE_DIFFICULTY",
    "CHANGE_TOPIC",
    "CLARIFY_QUESTION",
    "CONTINUE_INTERVIEW",
    # Backward compatibility aliases
    "NEW_QUESTION",
    "FOLLOW_UP",
    "CLARIFICATION",
    "CONTINUE",
}


async def evaluate_answer_node(state: InterviewWorkflowState) -> Dict[str, Any]:
    """Node 1: Evaluate candidate answer using Agent 5 via CentralOrchestrator."""
    from app.core.orchestrator import orchestrator

    active_q = state["active_question"]
    interview_state = state["interview_state"]

    evaluation = await orchestrator.run_answer_evaluation(
        question_text=active_q.get("question_text", ""),
        candidate_answer=state["candidate_answer"],
        reference_context=active_q.get("reference_context") or active_q.get("expected_answer"),
        difficulty=active_q.get("difficulty", interview_state.current_difficulty),
        topic_name=active_q.get("topic_name", interview_state.current_topic_name),
    )
    return {"evaluation": evaluation}


async def update_state_node(state: InterviewWorkflowState) -> Dict[str, Any]:
    """Node 2: Update InterviewState via InterviewStateEngine."""
    from app.core.orchestrator import orchestrator

    active_q = state["active_question"]
    updated_state = orchestrator.update_state_on_answer(
        state=state["interview_state"],
        question_id=active_q.get("question_id", ""),
        answer_text=state["candidate_answer"],
        modality=state.get("modality", "text"),
        duration_seconds=state.get("duration_seconds"),
        evaluation=state.get("evaluation"),
    )
    return {"interview_state": updated_state}


async def decision_policy_node(state: InterviewWorkflowState) -> Dict[str, Any]:
    """Node 3: Run DecisionPolicyAgent (Agent 3) to determine next adaptive action."""
    from app.core.orchestrator import orchestrator

    decision = orchestrator.evaluate_decision_policy(
        state=state["interview_state"],
        plan=None,
        accommodations=state.get("accommodations"),
    )
    return {"policy_decision": decision}


def route_after_policy(
    state: InterviewWorkflowState,
) -> Literal["generate_next_question", "end_interview"]:
    """Conditional edge routing for all DecisionPolicyAgent actions."""
    interview_state = state["interview_state"]
    decision: PolicyDecision | None = state.get("policy_decision")

    if interview_state.is_completed or (decision and decision.action == "END_INTERVIEW"):
        return "end_interview"

    if decision and decision.action in _NEXT_QUESTION_ACTIONS:
        return "generate_next_question"

    return "end_interview"


async def generate_next_question_node(state: InterviewWorkflowState) -> Dict[str, Any]:
    """Node 4a: Generate next adaptive question via RAG + Agent 4 with deterministic fallback."""
    from app.core.orchestrator import orchestrator

    interview_state = state["interview_state"]
    decision = state["policy_decision"]

    try:
        generated = await orchestrator.generate_adaptive_question(
            state=interview_state,
            decision=decision,
            db=state.get("db"),
            job_role=state.get("job_role"),
            accommodations=state.get("accommodations"),
            job_profile_snapshot=state.get("job_profile_snapshot"),
        )
        next_q = {
            "question_id": generated.question_id,
            "turn_index": interview_state.current_turn,
            "topic_id": decision.target_topic_id,
            "topic_name": decision.target_topic_name,
            "question_text": generated.question_text,
            "difficulty": decision.target_difficulty,
            "status": "pending",
        }
        return {"next_question": next_q}
    except Exception as exc:
        logger.warning("LangGraph generate_next_question_node failed (%s); using deterministic fallback.", exc)
        fallback_q = {
            "question_id": f"q_fallback_{interview_state.current_turn}",
            "turn_index": interview_state.current_turn,
            "topic_id": decision.target_topic_id if decision else interview_state.current_topic_id,
            "topic_name": decision.target_topic_name if decision else interview_state.current_topic_name,
            "question_text": (
                f"Can you walk through a practical example or trade-off related to "
                f"{decision.target_topic_name if decision else interview_state.current_topic_name}?"
            ),
            "difficulty": decision.target_difficulty if decision else interview_state.current_difficulty,
            "status": "pending",
        }
        return {"next_question": fallback_q, "error": str(exc)}


async def end_interview_node(state: InterviewWorkflowState) -> Dict[str, Any]:
    """Node 4b: Terminal node when interview completes."""
    return {"next_question": None}


def build_interview_workflow():
    """Build and compile the LangGraph StateGraph for an adaptive interview turn."""
    graph = StateGraph(InterviewWorkflowState)

    graph.add_node("evaluate_answer", evaluate_answer_node)
    graph.add_node("update_state", update_state_node)
    graph.add_node("decision_policy", decision_policy_node)
    graph.add_node("generate_next_question", generate_next_question_node)
    graph.add_node("end_interview", end_interview_node)

    graph.set_entry_point("evaluate_answer")
    graph.add_edge("evaluate_answer", "update_state")
    graph.add_edge("update_state", "decision_policy")
    graph.add_conditional_edges(
        "decision_policy",
        route_after_policy,
        {
            "generate_next_question": "generate_next_question",
            "end_interview": "end_interview",
        },
    )
    graph.add_edge("generate_next_question", END)
    graph.add_edge("end_interview", END)

    return graph.compile()


interview_workflow = build_interview_workflow()
