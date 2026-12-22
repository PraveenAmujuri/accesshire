from typing import List
from fastapi import APIRouter, Depends, Query
from app.api.dependencies import get_current_user
from app.schemas.job_profile import (
    JobProfileArchiveRequest,
    JobProfileCreate,
    JobProfileResponse,
    JobProfileUpdate,
)
from app.services.job_profile_service import JobProfileService

router = APIRouter(prefix="/job-profiles", tags=["Job Profiles"])


@router.get("", response_model=List[JobProfileResponse])
async def list_job_profiles(
    include_archived: bool = Query(default=False),
    current_user: dict = Depends(get_current_user),
):
    return await JobProfileService.list_profiles(
        user_id=current_user["id"],
        include_archived=include_archived,
    )


@router.post("", response_model=JobProfileResponse, status_code=201)
async def create_job_profile(
    payload: JobProfileCreate,
    current_user: dict = Depends(get_current_user),
):
    return await JobProfileService.create_profile(
        user_id=current_user["id"],
        payload=payload,
    )


@router.get("/{profile_id}", response_model=JobProfileResponse)
async def get_job_profile(
    profile_id: str,
    current_user: dict = Depends(get_current_user),
):
    return await JobProfileService.get_profile(
        profile_id=profile_id,
        user_id=current_user["id"],
    )


@router.put("/{profile_id}", response_model=JobProfileResponse)
async def update_job_profile(
    profile_id: str,
    payload: JobProfileUpdate,
    current_user: dict = Depends(get_current_user),
):
    return await JobProfileService.update_profile(
        profile_id=profile_id,
        user_id=current_user["id"],
        payload=payload,
    )


@router.patch("/{profile_id}/archive", response_model=JobProfileResponse)
async def archive_job_profile(
    profile_id: str,
    payload: JobProfileArchiveRequest,
    current_user: dict = Depends(get_current_user),
):
    return await JobProfileService.set_archive_status(
        profile_id=profile_id,
        user_id=current_user["id"],
        is_archived=payload.is_archived,
    )


@router.delete("/{profile_id}")
async def delete_job_profile(
    profile_id: str,
    current_user: dict = Depends(get_current_user),
):
    return await JobProfileService.delete_profile(
        profile_id=profile_id,
        user_id=current_user["id"],
    )


@router.get("/{profile_id}/progress")
async def get_job_profile_progress(
    profile_id: str,
    current_user: dict = Depends(get_current_user),
):
    from app.services.historical_comparison_service import HistoricalComparisonService
    return await HistoricalComparisonService.get_job_profile_progress(
        user_id=current_user["id"],
        profile_id=profile_id,
    )
