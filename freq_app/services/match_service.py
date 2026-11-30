"""Match service - manage matches and unmatching."""
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.models.match import Match
from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.pair_score import PairScore
from freq_app.schemas.match import MatchResponse, MatchListResponse, UnmatchRequest
from freq_app.schemas.user import UserProfilePublic
from freq_app.schemas.profile import ProfileWithScore
from freq_app.services.matching import MatchingService


class MatchService:
    """Manage user matches."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.matching_service = MatchingService(session)

    async def get_matches(self, user_id: str) -> MatchListResponse:
        """Get all active matches for a user."""
        uid = UUID(user_id)
        # Get matches where user is user_a or user_b
        query = select(Match).where(
            and_(
                or_(Match.user_a_id == uid, Match.user_b_id == uid),
                Match.unmatched_at.is_(None),
            )
        ).order_by(Match.created_at.desc())

        result = await self.session.execute(query)
        matches = result.scalars().all()

        match_responses = []
        for match in matches:
            # Get the other user
            other_id = match.user_b_id if match.user_a_id == uid else match.user_a_id
            other_user = await self.session.get(User, other_id)
            if not other_user or not other_user.is_active:
                continue

            # Get other user's profile and score
            other_profile = await self.matching_service.profile_service.get_profile(str(other_id))
            pair_score = await self._get_pair_score(user_id, str(other_id))

            user_public = UserProfilePublic(
                id=str(other_user.id),
                display_name=other_user.display_name,
                age=other_user.age,
                city=other_user.city or "",
                gender=other_user.gender,
            )

            if other_profile and pair_score:
                profile_resp = ProfileWithScore(
                    id=str(other_profile.id),
                    user_id=str(other_profile.user_id),
                    music=other_profile.music,
                    movies=other_profile.movies,
                    books=other_profile.books,
                    tv_shows=other_profile.tv_shows,
                    podcasts=other_profile.podcasts,
                    games=other_profile.games,
                    food=other_profile.food,
                    travel=other_profile.travel,
                    hobbies=other_profile.hobbies,
                    values=other_profile.values,
                    input_hash=other_profile.input_hash,
                    created_at=other_profile.created_at,
                    updated_at=other_profile.updated_at,
                    taste_score=pair_score.taste_score,
                    simulation_score=pair_score.simulation_score,
                    simulation_ci_low=pair_score.simulation_ci_low,
                    simulation_ci_high=pair_score.simulation_ci_high,
                    is_provisional=pair_score.is_provisional,
                )
            else:
                # Fallback
                from datetime import datetime, timezone
                now = datetime.now(timezone.utc)
                profile_resp = ProfileWithScore(
                    id="",
                    user_id=str(other_id),
                    created_at=now,
                    updated_at=now,
                    taste_score=0,
                    is_provisional=True,
                )

            match_responses.append(MatchResponse(
                match_id=str(match.id),
                user=user_public,
                profile=profile_resp,
                matched_at=match.created_at,
            ))

        return MatchListResponse(
            matches=match_responses,
            total_count=len(match_responses),
        )

    async def _get_pair_score(self, user1_id: str, user2_id: str) -> Optional[PairScore]:
        """Get pair score for two users."""
        user_a_id, user_b_id = PairScore.canonical_order(UUID(user1_id), UUID(user2_id))
        result = await self.session.execute(
            select(PairScore).where(
                and_(
                    PairScore.user_a_id == user_a_id,
                    PairScore.user_b_id == user_b_id,
                )
            )
        )
        return result.scalar_one_or_none()

    async def unmatch(self, user_id: str, match_id: str) -> bool:
        """Unmatch (soft delete) a match."""
        match = await self.session.get(Match, UUID(match_id))
        if not match:
            return False

        uid = UUID(user_id)
        # Verify user is part of this match
        if match.user_a_id != uid and match.user_b_id != uid:
            return False

        # Soft delete
        from datetime import datetime, timezone
        match.unmatched_at = datetime.now(timezone.utc)
        await self.session.flush()
        return True

    async def get_match(self, match_id: str) -> Optional[Match]:
        """Get match by ID."""
        return await self.session.get(Match, UUID(match_id))