from typing import List, Literal
from pydantic import BaseModel, Field


class SkillGapItem(BaseModel):
    skill_name: str
    related_topic: str
    severity: Literal["high", "medium", "low"]
    priority_rank: int = Field(ge=1)
    evidence: List[str] = Field(default_factory=list)
    explanation: str
    recommended_activities: List[str] = Field(default_factory=list)
    practice_exercises: List[str] = Field(default_factory=list)
    measurable_goal: str


class SkillGapLearningSchema(BaseModel):
    """Structured output schema for Agent 7 (Skill Gap & Learning Agent)."""
    overall_assessment: str
    identified_gaps: List[SkillGapItem] = Field(default_factory=list)
    insufficient_evidence_areas: List[str] = Field(default_factory=list)
    learning_progression: List[str] = Field(default_factory=list)
    analysis_source: Literal["gemini", "heuristic_fallback"] = "gemini"
