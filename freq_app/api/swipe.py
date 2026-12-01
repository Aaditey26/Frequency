"""Swipe API endpoints."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.swipe import SwipeService
from freq_app.schemas.feed import SwipeRequest, SwipeResponse
from freq_app.api.auth import get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/swipe", tags=["swipe"])


@router.post("", response_model=SwipeResponse)
async def swipe(
    request: SwipeRequest,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Swipe left (pass) or right (like) on a user (requires onboarding complete)."""
    target_uid = UUID(request.swiped_user_id)
    # Validate target user exists and is active
    target_user = await session.get(User, target_uid)
    if not target_user or not target_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Can't swipe on self
    if current_user.id == target_uid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot swipe on yourself",
        )

    # Check if blocked
    from freq_app.models.block import Block
    from sqlalchemy import select, and_, or_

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
            detail="Cannot swipe on blocked user",
        )

    # Check if already matched
    from freq_app.models.match import Match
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

    swipe_service = SwipeService(session)
    result = await swipe_service.swipe(str(current_user.id), request)

    return result


@router.get("/history")
async def get_swipe_history(
    direction: str | None = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get current user's swipe history (requires onboarding complete)."""
    swipe_service = SwipeService(session)
    swipes = await swipe_service.get_swipe_history(
        str(current_user.id),
        direction=direction,
        limit=limit,
    )

    return {
        "swipes": [
            {
                "id": str(s.id),
                "swiped_user_id": str(s.swiped_id),
                "direction": s.direction,
                "created_at": s.created_at,
            }
            for s in swipes
        ]
    }