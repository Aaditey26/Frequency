"""Preferences API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.preference import PreferenceService
from freq_app.schemas.preference import (
    PreferenceResponse, PreferenceCreate, PreferenceUpdate,
)
from freq_app.api.auth import get_current_user, get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/preferences", tags=["preferences"])


@router.get("", response_model=PreferenceResponse)
async def get_my_preferences(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current user's matching preferences (allows incomplete during onboarding)."""
    service = PreferenceService(session)
    prefs = await service.get_preferences(str(current_user.id))
    if not prefs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preferences not found",
        )

    return PreferenceResponse(
        id=str(prefs.id),
        user_id=str(prefs.user_id),
        min_age=prefs.min_age,
        max_age=prefs.max_age,
        genders_of_interest=prefs.genders_of_interest,
        cities_of_interest=prefs.cities_of_interest,
        max_distance_km=prefs.max_distance_km,
        created_at=prefs.created_at,
        updated_at=prefs.updated_at,
    )


@router.post("", response_model=PreferenceResponse, status_code=status.HTTP_201_CREATED)
async def create_preferences(
    request: PreferenceCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create matching preferences for current user (allows incomplete during onboarding)."""
    # Use current user's ID (ignore any user_id in request)
    from freq_app.schemas.preference import PreferenceCreate as PreferenceCreateSchema
    from uuid import UUID
    pref_create = PreferenceCreateSchema(
        **request.model_dump(exclude={"user_id"}),
        user_id=current_user.id,
    )

    # Validate age range
    if pref_create.min_age > pref_create.max_age:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="min_age cannot be greater than max_age",
        )

    service = PreferenceService(session)
    try:
        prefs = await service.create_preferences(pref_create)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    await session.commit()

    return PreferenceResponse(
        id=str(prefs.id),
        user_id=str(prefs.user_id),
        min_age=prefs.min_age,
        max_age=prefs.max_age,
        genders_of_interest=prefs.genders_of_interest,
        cities_of_interest=prefs.cities_of_interest,
        max_distance_km=prefs.max_distance_km,
        created_at=prefs.created_at,
        updated_at=prefs.updated_at,
    )


@router.patch("", response_model=PreferenceResponse)
async def update_preferences(
    request: PreferenceUpdate,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Update matching preferences (requires onboarding complete)."""
    # Validate age range if both provided
    if request.min_age is not None and request.max_age is not None:
        if request.min_age > request.max_age:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="min_age cannot be greater than max_age",
            )

    service = PreferenceService(session)
    prefs = await service.update_preferences(str(current_user.id), request)
    if not prefs:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Preferences not found",
        )

    await session.commit()

    return PreferenceResponse(
        id=str(prefs.id),
        user_id=str(prefs.user_id),
        min_age=prefs.min_age,
        max_age=prefs.max_age,
        genders_of_interest=prefs.genders_of_interest,
        cities_of_interest=prefs.cities_of_interest,
        max_distance_km=prefs.max_distance_km,
        created_at=prefs.created_at,
        updated_at=prefs.updated_at,
    )