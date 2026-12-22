from typing import List, Literal, Optional
from pydantic import BaseModel, Field


ExperienceLevel = Literal["fresher", "intermediate", "advanced"]
PreferredDifficulty = Literal["easy", "medium", "hard"]
ProfileSource = Literal["recommended", "custom"]


class JobProfileCreate(BaseModel):
    job_title: str = Field(..., min_length=2, max_length=120)
    job_domain: str = Field(default="Software Engineering", max_length=120)
    job_description: str = Field(default="", max_length=5000)
    required_skills: List[str] = Field(default_factory=list)
    experience_level: ExperienceLevel = "fresher"
    preferred_difficulty: PreferredDifficulty = "medium"
    source: ProfileSource = "custom"


class JobProfileUpdate(BaseModel):
    job_title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    job_domain: Optional[str] = Field(default=None, max_length=120)
    job_description: Optional[str] = Field(default=None, max_length=5000)
    required_skills: Optional[List[str]] = None
    experience_level: Optional[ExperienceLevel] = None
    preferred_difficulty: Optional[PreferredDifficulty] = None


class JobProfileArchiveRequest(BaseModel):
    is_archived: bool


class JobProfileResponse(BaseModel):
    profile_id: str
    user_id: str
    job_title: str
    job_domain: str
    job_description: str
    required_skills: List[str]
    experience_level: str
    preferred_difficulty: str
    source: str
    is_archived: bool
    created_at: str
    updated_at: str


class JobParseRequest(BaseModel):
    title: Optional[str] = ""
    description: str = Field(..., min_length=10, max_length=10000)


class JobParseResponse(BaseModel):
    job_title: str
    domain: str
    required_skills: List[str]
    experience_level: ExperienceLevel
    relevant_topics: List[str]


class RecommendedRoleResponse(BaseModel):
    role_id: str
    job_title: str
    job_domain: str
    job_description: str
    required_skills: List[str]
    recommended_experience_level: ExperienceLevel
    match_score: int
    matched_skills: List[str]
    is_practice_role: bool = True
