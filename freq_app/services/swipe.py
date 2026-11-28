"""Swipe service - handle swipe actions and mutual match detection."""
from typing import Optional
from uuid import UUID
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.models.swipe import Swipe, SwipeDirection
from freq_app.models.match import Match
from freq_app.models.user import User
from freq_app.services.matching import MatchingService
from freq_app.schemas.feed import SwipeRequest, SwipeResponse


class SwipeService:
    """Handle swipe actions and mutual match creation."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.matching_service = MatchingService(session)

    async def swipe(
        self,
        swiper_id: str,
        swipe_request: SwipeRequest,
    ) -> SwipeResponse:
        """Record a swipe and check for mutual match."""
        swiped_id = swipe_request.swiped_user_id
        direction = swipe_request.direction

        swiper_uid = UUID(swiper_id)
        swiped_uid = UUID(swiped_id)

        # Validate users exist and are active
        swiper = await self.session.get(User, swiper_uid)
        swiped = await self.session.get(User, swiped_uid)

        if not swiper or not swiped:
            raise ValueError("User not found")
        if not swiper.is_active or not swiped.is_active:
            raise ValueError("User not active")
        if swiper_uid == swiped_uid:
            raise ValueError("Cannot swipe on yourself")

        # Check if already swiped (idempotent)
        existing_swipe = await self.session.execute(
            select(Swipe).where(
                and_(
                    Swipe.swiper_id == swiper_uid,
                    Swipe.swiped_id == swiped_uid,
                )
            )
        )
        existing = existing_swipe.scalar_one_or_none()

        is_match = False
        match_id = None
        message = "Swipe recorded"

        if existing:
            # Update direction if changed
            if existing.direction != direction:
                existing.direction = direction
                message = "Swipe updated"
        else:
            # Create new swipe
            swipe = Swipe(
                swiper_id=swiper_uid,
                swiped_id=swiped_uid,
                direction=direction,
            )
            self.session.add(swipe)
            message = "Swipe recorded"

        await self.session.flush()

        # Check for mutual match (only on right swipe)
        if direction == SwipeDirection.RIGHT:
            # Check if other user also swiped right
            reverse_swipe = await self.session.execute(
                select(Swipe).where(
                    and_(
                        Swipe.swiper_id == swiped_uid,
                        Swipe.swiped_id == swiper_uid,
                        Swipe.direction == SwipeDirection.RIGHT,
                    )
                )
            )
            mutual = reverse_swipe.scalar_one_or_none()

            if mutual:
                # Create match
                match = await self._create_match(str(swiper_uid), str(swiped_uid))
                is_match = True
                match_id = str(match.id)
                message = "It's a match!"

        await self.session.commit()

        return SwipeResponse(
            swipe_id=str(existing.id) if existing else str(swipe.id),
            direction=direction,
            is_match=is_match,
            match_id=match_id,
            message=message,
        )

    async def _create_match(self, user1_id: str, user2_id: str) -> Match:
        """Create a mutual match with canonical ordering."""
        user_a_id, user_b_id = Match.canonical_order(UUID(user1_id), UUID(user2_id))

        # Check if match already exists
        existing = await self.session.execute(
            select(Match).where(
                and_(
                    Match.user_a_id == user_a_id,
                    Match.user_b_id == user_b_id,
                    Match.unmatched_at.is_(None),
                )
            )
        )
        existing_match = existing.scalar_one_or_none()
        if existing_match:
            return existing_match

        match = Match(
            user_a_id=user_a_id,
            user_b_id=user_b_id,
        )
        self.session.add(match)
        await self.session.flush()
        await self.session.refresh(match)
        return match

    async def get_swipe_history(
        self,
        user_id: str,
        direction: Optional[str] = None,
        limit: int = 50,
    ) -> list[Swipe]:
        """Get user's swipe history."""
        uid = UUID(user_id)
        query = select(Swipe).where(Swipe.swiper_id == uid)
        if direction:
            query = query.where(Swipe.direction == direction)
        query = query.order_by(Swipe.created_at.desc()).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())