from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from app.api.dependencies import get_current_user
from app.schemas.job_profile import (
    JobParseRequest,
    JobParseResponse,
    RecommendedRoleResponse,
)
from app.services.job_profile_service import JobProfileService

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post("/parse", response_model=JobParseResponse)
async def parse_job_description(
    payload: JobParseRequest,
    current_user: dict = Depends(get_current_user),
):
    """Extracts structured role, domain, skills, and experience level using Agent 1."""
    return JobProfileService.parse_job_description(
        title=payload.title or "",
        description=payload.description,
    )


@router.get("/recommendations", response_model=List[RecommendedRoleResponse])
async def get_recommended_practice_roles(
    skills: Optional[str] = Query(default=None, description="Comma-separated candidate skills"),
    interests: Optional[str] = Query(default=None, description="Comma-separated candidate interests"),
    current_user: dict = Depends(get_current_user),
):
    """
    Returns curated practice-role recommendations ranked by skill/interest overlap.
    Never uses or exposes disability categories.
    """
    skill_list = [s.strip() for s in skills.split(",")] if skills else []
    interest_list = [i.strip() for i in interests.split(",")] if interests else []
    return JobProfileService.get_recommendations(
        candidate_skills=skill_list,
        interests=interest_list,
    )
