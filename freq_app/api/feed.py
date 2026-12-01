"""Feed API endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.feed import FeedService
from freq_app.schemas.feed import FeedResponse, FeedItem
from freq_app.api.auth import get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("", response_model=FeedResponse)
async def get_feed(
    limit: int = Query(20, ge=1, le=50),
    cursor: str | None = Query(None),
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get personalized feed of potential matches (requires onboarding complete)."""
    # Check if user has a taste profile
    from freq_app.services.profile import ProfileService
    profile_service = ProfileService(session)
    profile = await profile_service.get_profile(str(current_user.id))
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete your taste profile first",
        )

    feed_service = FeedService(session)
    feed = await feed_service.get_feed(
        user_id=str(current_user.id),
        limit=limit,
        cursor=cursor,
    )

    return feed


@router.get("/{user_id}/preview", response_model=FeedItem)
async def get_profile_preview(
    user_id: str,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get a single profile preview with compatibility score."""
    target_uid = UUID(user_id)
    # Check if already swiped/matched/blocked
    from freq_app.models.swipe import Swipe
    from freq_app.models.match import Match
    from freq_app.models.block import Block
    from sqlalchemy import select, and_, or_

    # Check swipe
    swipe = await session.execute(
        select(Swipe).where(
            and_(
                Swipe.swiper_id == current_user.id,
                Swipe.swiped_id == target_uid,
            )
        )
    )
    if swipe.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already swiped on this user",
        )

    # Check match
    match = await session.execute(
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
    if match.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Already matched with this user",
        )

    # Check block
    block = await session.execute(
        select(Block).where(
            or_(
                and_(Block.blocker_id == current_user.id, Block.blocked_id == target_uid),
                and_(Block.blocker_id == target_uid, Block.blocked_id == current_user.id),
            )
        )
    )
    if block.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User is blocked",
        )

    # Get profile and score
    from freq_app.services.profile import ProfileService
    from freq_app.models.pair_score import PairScore
    from freq_app.services.matching import MatchingService

    profile_service = ProfileService(session)
    profile = await profile_service.get_profile(user_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found",
        )

    user = await session.get(User, target_uid)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Get or compute pair score
    matching_service = MatchingService(session)
    pair_score = await matching_service.get_or_create_pair_score(
        str(current_user.id), user_id
    )

    from freq_app.schemas.user import UserProfilePublic
    from freq_app.schemas.profile import ProfileResponse

    user_public = UserProfilePublic(
        id=str(user.id),
        display_name=user.display_name,
        age=user.age,
        city=user.city or "",
        gender=user.gender,
    )

    profile_resp = ProfileResponse(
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
    )

    # Generate match reasons
    reasons = []
    if pair_score.simulation_score is not None:
        reasons.append(f"{pair_score.simulation_score:.0f}% long-term compatibility")
    else:
        reasons.append(f"{pair_score.taste_score:.0f}% taste compatibility")

    return FeedItem(
        user=user_public,
        profile=profile_resp,
        taste_score=pair_score.taste_score,
        simulation_score=pair_score.simulation_score,
        simulation_ci_low=pair_score.simulation_ci_low,
        simulation_ci_high=pair_score.simulation_ci_high,
        is_provisional=pair_score.is_provisional,
        match_reasons=reasons,
    )