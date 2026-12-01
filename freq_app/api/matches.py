"""Matches API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.match_service import MatchService
from freq_app.schemas.match import MatchListResponse, UnmatchRequest
from freq_app.api.auth import get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/matches", tags=["matches"])


@router.get("", response_model=MatchListResponse)
async def get_matches(
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get all active matches for current user (requires onboarding complete)."""
    match_service = MatchService(session)
    matches = await match_service.get_matches(str(current_user.id))
    return matches


@router.post("/unmatch")
async def unmatch(
    request: UnmatchRequest,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Unmatch from a user (requires onboarding complete)."""
    match_service = MatchService(session)
    success = await match_service.unmatch(str(current_user.id), request.match_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found or not authorized",
        )

    await session.commit()
    return {"message": "Successfully unmatched"}


@router.get("/{match_id}")
async def get_match(
    match_id: str,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get match details (requires onboarding complete)."""
    match_service = MatchService(session)
    match = await match_service.get_match(match_id)
    if not match:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Match not found",
        )

    # Verify user is part of this match
    if match.user_a_id != current_user.id and match.user_b_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this match",
        )

    other_id = match.user_b_id if match.user_a_id == current_user.id else match.user_a_id
    other_user = await session.get(User, other_id)

    from freq_app.schemas.user import UserProfilePublic
    from freq_app.services.profile import ProfileService

    profile_service = ProfileService(session)
    other_profile = await profile_service.get_profile(str(other_id))

    match_service = MatchService(session)
    pair_score = await match_service._get_pair_score(str(current_user.id), str(other_id))

    return {
        "match_id": str(match.id),
        "user": UserProfilePublic(
            id=str(other_user.id),
            display_name=other_user.display_name,
            age=other_user.age,
            city=other_user.city or "",
            gender=other_user.gender,
        ),
        "profile": other_profile,
        "taste_score": pair_score.taste_score if pair_score else None,
        "simulation_score": pair_score.simulation_score if pair_score else None,
        "simulation_ci": [pair_score.simulation_ci_low, pair_score.simulation_ci_high] if pair_score and pair_score.simulation_ci_low else None,
        "matched_at": match.created_at,
    }