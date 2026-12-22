from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


class JobProfileModel(BaseModel):
    profile_id: str
    user_id: str
    job_title: str
    job_domain: str = "Software Engineering"
    job_description: str = ""
    required_skills: List[str] = Field(default_factory=list)
    experience_level: str = "fresher"  # fresher, intermediate, advanced
    preferred_difficulty: str = "medium"  # easy, medium, hard
    source: str = "custom"  # recommended, custom
    is_archived: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
