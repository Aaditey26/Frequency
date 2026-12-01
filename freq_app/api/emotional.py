"""Emotional profile API endpoints (private data)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.emotional import EmotionalProfileService
from freq_app.schemas.emotional import (
    EmotionalProfileResponse, EmotionalProfileCreate, EmotionalProfileUpdate,
)
from freq_app.api.auth import get_current_user, get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/emotional", tags=["emotional"])


@router.get("", response_model=EmotionalProfileResponse | None)
async def get_my_emotional_profile(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current user's emotional profile (private). Returns 200 with null if not found."""
    service = EmotionalProfileService(session)
    profile = await service.get_emotional_profile(str(current_user.id))
    if not profile:
        return None

    return EmotionalProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        big_five=profile.big_five,
        attachment=profile.attachment,
        conflict_style=profile.conflict_style,
        social_energy=profile.social_energy,
        easy_situations=profile.easy_situations,
        hard_situations=profile.hard_situations,
        input_hash=profile.input_hash,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.post("", response_model=EmotionalProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_emotional_profile(
    request: EmotionalProfileCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create emotional profile for current user."""
    # Validate user_id if provided (ignore empty string)
    if request.user_id and request.user_id != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot create emotional profile for another user",
        )
    # Use current user's ID
    from freq_app.schemas.emotional import EmotionalProfileCreate as EmotionalProfileCreateSchema
    profile_create = EmotionalProfileCreateSchema(
        **request.model_dump(exclude={"user_id"}),
        user_id=str(current_user.id),
    )

    service = EmotionalProfileService(session)
    try:
        profile = await service.create_emotional_profile(profile_create)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    # Trigger score recomputation
    from freq_app.services.matching import MatchingService
    matching_service = MatchingService(session)
    await matching_service.recompute_all_scores_for_user(str(current_user.id))

    await session.commit()

    return EmotionalProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        big_five=profile.big_five,
        attachment=profile.attachment,
        conflict_style=profile.conflict_style,
        social_energy=profile.social_energy,
        easy_situations=profile.easy_situations,
        hard_situations=profile.hard_situations,
        input_hash=profile.input_hash,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.patch("", response_model=EmotionalProfileResponse)
async def update_emotional_profile(
    request: EmotionalProfileUpdate,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Update emotional profile (requires onboarding complete)."""
    service = EmotionalProfileService(session)
    profile = await service.update_emotional_profile(str(current_user.id), request)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emotional profile not found",
        )

    # Trigger score recomputation
    from freq_app.services.matching import MatchingService
    matching_service = MatchingService(session)
    await matching_service.recompute_all_scores_for_user(str(current_user.id))

    await session.commit()

    return EmotionalProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        big_five=profile.big_five,
        attachment=profile.attachment,
        conflict_style=profile.conflict_style,
        social_energy=profile.social_energy,
        easy_situations=profile.easy_situations,
        hard_situations=profile.hard_situations,
        input_hash=profile.input_hash,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_emotional_profile(
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Delete emotional profile (requires onboarding complete)."""
    service = EmotionalProfileService(session)
    deleted = await service.delete_emotional_profile(str(current_user.id))
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Emotional profile not found",
        )
    await session.commit()


@router.post("/trigger-matching")
async def trigger_matching_worker(
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Trigger background matching worker for current user's pairs (requires onboarding complete).

    Runs one batch of Stage 2 simulations for pairs involving the current user.
    """
    from freq_app.workers.simulation_worker import run_simulation_worker_once, WorkerConfig
    from freq_app.services.matching import MatchingService

    matching_service = MatchingService(session)

    # First, ensure all pair scores exist for this user (taste scores)
    await matching_service.recompute_all_scores_for_user(str(current_user.id))
    await session.commit()

    # Then run one batch of simulations
    config = WorkerConfig(batch_size=10, simulation_runs=50)
    processed = await run_simulation_worker_once(session, config)

    return {
        "message": f"Matching worker triggered, processed {processed} pairs",
        "pairs_processed": processed,
    }