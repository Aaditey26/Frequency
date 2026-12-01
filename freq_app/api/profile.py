"""Profile (taste) API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.profile import ProfileService
from freq_app.schemas.profile import (
    ProfileResponse, ProfileCreate, ProfileUpdate, ProfileWithScore,
)
from freq_app.api.auth import get_current_user, get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileResponse)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current user's taste profile (allows incomplete during onboarding)."""
    profile_service = ProfileService(session)
    profile = await profile_service.get_profile(str(current_user.id))
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Create one first.",
        )

    return ProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        first_name=profile.first_name,
        bio=profile.bio,
        music=profile.music,
        movies=profile.movies,
        books=profile.books,
        tv_shows=profile.tv_shows,
        podcasts=profile.podcasts,
        games=profile.games,
        food=profile.food,
        travel=profile.travel,
        hobbies=profile.hobbies,
        values=profile.values,
        input_hash=profile.input_hash,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.post("", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_profile(
    request: ProfileCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create taste profile for current user (allows incomplete during onboarding)."""
    # Validate user_id if provided (ignore empty string)
    if request.user_id and request.user_id != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot create profile for another user",
        )
    # Use current user's ID
    from freq_app.schemas.profile import ProfileCreate as ProfileCreateSchema
    profile_create = ProfileCreateSchema(
        **request.model_dump(exclude={"user_id"}),
        user_id=str(current_user.id),
    )

    profile_service = ProfileService(session)
    try:
        profile = await profile_service.create_profile(profile_create)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    # Trigger pair score computation for this user with all other users
    from freq_app.services.matching import MatchingService
    matching_service = MatchingService(session)
    await matching_service.recompute_all_scores_for_user(str(current_user.id))

    await session.commit()

    return ProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        first_name=profile.first_name,
        bio=profile.bio,
        music=profile.music,
        movies=profile.movies,
        books=profile.books,
        tv_shows=profile.tv_shows,
        podcasts=profile.podcasts,
        games=profile.games,
        food=profile.food,
        travel=profile.travel,
        hobbies=profile.hobbies,
        values=profile.values,
        input_hash=profile.input_hash,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.patch("", response_model=ProfileResponse)
async def update_profile(
    request: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Update taste profile (allows incomplete during onboarding)."""
    profile_service = ProfileService(session)
    profile = await profile_service.update_profile(str(current_user.id), request)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    # If profile changed, trigger score recomputation
    from freq_app.services.matching import MatchingService
    matching_service = MatchingService(session)
    await matching_service.recompute_all_scores_for_user(str(current_user.id))

    await session.commit()

    return ProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        first_name=profile.first_name,
        bio=profile.bio,
        music=profile.music,
        movies=profile.movies,
        books=profile.books,
        tv_shows=profile.tv_shows,
        podcasts=profile.podcasts,
        games=profile.games,
        food=profile.food,
        travel=profile.travel,
        hobbies=profile.hobbies,
        values=profile.values,
        input_hash=profile.input_hash,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Delete taste profile (requires onboarding complete)."""
    profile_service = ProfileService(session)
    deleted = await profile_service.delete_profile(str(current_user.id))
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )
    await session.commit()


@router.get("/{user_id}", response_model=ProfileWithScore)
async def get_user_profile_with_score(
    user_id: str,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get another user's profile with compatibility score (for matches, requires onboarding complete)."""
    from uuid import UUID
    # Check if users are matched
    from freq_app.models.match import Match
    from sqlalchemy import select, and_, or_

    target_uid = UUID(user_id)
    match_result = await session.execute(
        select(Match).where(
            and_(
                or_(
                    and_(Match.user_a_id == current_user.id, Match.user_b_id == target_uid),
                    and_(Match.user_a_id == target_uid, Match.user_b_id == current_user.id),
                ),
                Match.unmatched_at.is_(None),
            )
        )
    )
    match = match_result.scalar_one_or_none()
    if not match:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Can only view profiles of matched users",
        )

    profile_service = ProfileService(session)
    profile = await profile_service.get_profile(user_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    # Get pair score
    from freq_app.models.pair_score import PairScore
    user_a_id, user_b_id = PairScore.canonical_order(current_user.id, target_uid)
    score_result = await session.execute(
        select(PairScore).where(
            and_(
                PairScore.user_a_id == user_a_id,
                PairScore.user_b_id == user_b_id,
            )
        )
    )
    pair_score = score_result.scalar_one_or_none()

    return ProfileWithScore(
        id=str(profile.id),
        user_id=str(profile.user_id),
        music=profile.music,
        movies=profile.movies,
        books=profile.books,
        tv_shows=profile.tv_shows,
        podcasts=profile.podcasts,
        games=profile.games,
        food=profile.food,
        travel=profile.travel,
        hobbies=profile.hobbies,
        values=profile.values,
        input_hash=profile.input_hash,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
        taste_score=pair_score.taste_score if pair_score else 0,
        simulation_score=pair_score.simulation_score if pair_score else None,
        simulation_ci_low=pair_score.simulation_ci_low if pair_score else None,
        simulation_ci_high=pair_score.simulation_ci_high if pair_score else None,
        is_provisional=pair_score.is_provisional if pair_score else True,
    )