"""Block service - manage user blocks."""
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.models.block import Block
from freq_app.models.user import User
from freq_app.schemas.block import BlockRequest, BlockResponse, BlockListResponse
from freq_app.schemas.user import UserProfilePublic


class BlockService:
    """Manage user blocks."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def block_user(self, blocker_id: str, block_request: BlockRequest) -> BlockResponse:
        """Block a user."""
        blocked_id = block_request.blocked_user_id

        blocker_uid = UUID(blocker_id)
        blocked_uid = UUID(blocked_id)

        # Validate
        if blocker_uid == blocked_uid:
            raise ValueError("Cannot block yourself")

        blocked_user = await self.session.get(User, blocked_uid)
        if not blocked_user:
            raise ValueError("User not found")

        # Check if already blocked
        existing = await self.session.execute(
            select(Block).where(
                and_(
                    Block.blocker_id == blocker_uid,
                    Block.blocked_id == blocked_uid,
                )
            )
        )
        if existing.scalar_one_or_none():
            raise ValueError("User already blocked")

        # Create block
        block = Block(
            blocker_id=blocker_uid,
            blocked_id=blocked_uid,
            reason=block_request.reason,
        )
        self.session.add(block)
        await self.session.flush()
        await self.session.refresh(block)

        # Also remove any existing match
        from freq_app.models.match import Match
        from freq_app.services.match_service import MatchService
        match_service = MatchService(self.session)
        # Find and unmatch
        match_query = select(Match).where(
            and_(
                or_(
                    and_(Match.user_a_id == blocker_uid, Match.user_b_id == blocked_uid),
                    and_(Match.user_a_id == blocked_uid, Match.user_b_id == blocker_uid),
                ),
                Match.unmatched_at.is_(None),
            )
        )
        match_result = await self.session.execute(match_query)
        match = match_result.scalar_one_or_none()
        if match:
            from datetime import datetime, timezone
            match.unmatched_at = datetime.now(timezone.utc)

        await self.session.commit()

        return BlockResponse(
            block_id=str(block.id),
            blocked_user=UserProfilePublic(
                id=str(blocked_user.id),
                display_name=blocked_user.display_name,
                age=blocked_user.age,
                city=blocked_user.city or "",
                gender=blocked_user.gender,
            ),
            reason=block.reason,
            created_at=block.created_at,
            message="User blocked successfully",
        )

    async def unblock_user(self, blocker_id: str, blocked_id: str) -> bool:
        """Unblock a user."""
        blocker_uid = UUID(blocker_id)
        blocked_uid = UUID(blocked_id)
        block = await self.session.execute(
            select(Block).where(
                and_(
                    Block.blocker_id == blocker_uid,
                    Block.blocked_id == blocked_uid,
                )
            )
        )
        block = block.scalar_one_or_none()
        if not block:
            return False

        await self.session.delete(block)
        await self.session.commit()
        return True

    async def get_blocked_users(self, blocker_id: str) -> BlockListResponse:
        """Get list of users blocked by this user."""
        blocker_uid = UUID(blocker_id)
        result = await self.session.execute(
            select(Block).where(Block.blocker_id == blocker_uid)
            .order_by(Block.created_at.desc())
        )
        blocks = result.scalars().all()

        block_responses = []
        for block in blocks:
            blocked_user = await self.session.get(User, block.blocked_id)
            if blocked_user:
                block_responses.append(BlockResponse(
                    block_id=str(block.id),
                    blocked_user=UserProfilePublic(
                        id=str(blocked_user.id),
                        display_name=blocked_user.display_name,
                        age=blocked_user.age,
                        city=blocked_user.city or "",
                        gender=blocked_user.gender,
                    ),
                    reason=block.reason,
                    created_at=block.created_at,
                ))

        return BlockListResponse(
            blocks=block_responses,
            total_count=len(block_responses),
        )

    async def is_blocked(self, user1_id: str, user2_id: str) -> bool:
        """Check if either user has blocked the other."""
        u1 = UUID(user1_id)
        u2 = UUID(user2_id)
        result = await self.session.execute(
            select(Block).where(
                or_(
                    and_(Block.blocker_id == u1, Block.blocked_id == u2),
                    and_(Block.blocker_id == u2, Block.blocked_id == u1),
                )
            )
        )
        return result.scalar_one_or_none() is not None