from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class TopicPerformanceSummary(BaseModel):
    topic_name: str
    questions_answered: int = Field(ge=0)
    average_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    strengths: List[str] = Field(default_factory=list)
    improvement_areas: List[str] = Field(default_factory=list)


class InterviewFeedbackSchema(BaseModel):
    """Structured output schema for Agent 6 (Feedback Agent)."""
    overall_feedback: str
    overall_performance_level: Literal["strong", "solid", "developing", "needs_improvement"]
    average_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    key_strengths: List[str] = Field(default_factory=list)
    areas_for_improvement: List[str] = Field(default_factory=list)
    technical_performance_summary: str
    communication_and_structure_feedback: str
    actionable_recommendations: List[str] = Field(default_factory=list)
    per_topic_performance: List[TopicPerformanceSummary] = Field(default_factory=list)
    feedback_source: Literal["gemini", "heuristic_fallback"] = "gemini"
