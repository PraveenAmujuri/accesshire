from typing import List, Literal, Optional
from pydantic import BaseModel, Field
from app.schemas.state import TurnEvaluation


class AnswerEvaluationSchema(BaseModel):
    """
    Structured output schema for Agent 5 (Answer Evaluation Agent).
    All scores are normalized to 0.0 - 100.0.
    """
    technical_correctness_score: float = Field(ge=0.0, le=100.0)
    relevance_score: float = Field(ge=0.0, le=100.0)
    depth_score: float = Field(ge=0.0, le=100.0)
    conceptual_understanding_score: float = Field(ge=0.0, le=100.0)
    overall_score: float = Field(ge=0.0, le=100.0)
    actionable_feedback: List[str] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    improvement_areas: List[str] = Field(default_factory=list)
    rubric_summary: str = ""
    evaluation_source: Literal["gemini", "heuristic_fallback"] = "gemini"

    def to_turn_evaluation(self) -> TurnEvaluation:
        """Convert AnswerEvaluationSchema to TurnEvaluation for InterviewStateEngine."""
        return TurnEvaluation(
            relevance_score=round(self.relevance_score, 2),
            technical_accuracy_score=round(self.technical_correctness_score, 2),
            depth_score=round(self.depth_score, 2),
            overall_turn_score=round(self.overall_score, 2),
            feedback_notes=list(self.actionable_feedback),
            raw_evaluator_output=self.model_dump(),
        )
