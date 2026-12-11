from typing import Any, Dict, Optional, TypedDict
from app.schemas.policy import PolicyDecision
from app.schemas.state import InterviewState, TurnEvaluation


class InterviewWorkflowState(TypedDict, total=False):
    """Typed state passed through the LangGraph adaptive interview StateGraph."""
    interview_state: InterviewState
    active_question: Dict[str, Any]
    candidate_answer: str
    modality: str
    duration_seconds: Optional[int]
    evaluation: Optional[TurnEvaluation]
    policy_decision: Optional[PolicyDecision]
    next_question: Optional[Dict[str, Any]]
    db: Any
    job_role: Optional[str]
    error: Optional[str]
