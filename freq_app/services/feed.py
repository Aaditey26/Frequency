"""Feed service - rank-weighted sampling with exploration."""
import random
from typing import List, Optional, Tuple
from uuid import UUID
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.pair_score import PairScore
from freq_app.models.swipe import Swipe
from freq_app.models.block import Block
from freq_app.models.match import Match
from freq_app.models.preference import Preference
from freq_app.schemas.feed import FeedItem, FeedResponse
from freq_app.schemas.user import UserProfilePublic
from freq_app.schemas.profile import ProfileResponse
from freq_app.services.matching import MatchingService
from freq_app.services.preference import PreferenceService


class FeedService:
    """Generate personalized feed using rank-weighted sampling."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.matching_service = MatchingService(session)

    def _rank_weighted_sample(
        self,
        candidates: List[Tuple[User, Profile, PairScore]],
        count: int,
        exploration_share: float = 0.2,
    ) -> List[Tuple[User, Profile, PairScore]]:
        """Sample candidates using rank-weighted probabilities with exploration.

        Args:
            candidates: List of (user, profile, pair_score) tuples, pre-sorted by score desc
            count: Number of items to return
            exploration_share: Fraction of slots for random exploration (0-1)

        Returns:
            Sampled candidates
        """
        if not candidates:
            return []

        n = len(candidates)
        explore_count = int(count * exploration_share)
        exploit_count = count - explore_count

        # Exploitation: weighted by rank (higher rank = higher weight)
        # Weight = 1 / (rank + 1) for rank 0, 1, 2, ...
        exploit_candidates = candidates[:exploit_count * 3]  # Pool for exploitation
        if exploit_candidates:
            weights = [1.0 / (i + 1) for i in range(len(exploit_candidates))]
            total_weight = sum(weights)
            probs = [w / total_weight for w in weights]

            # Sample without replacement using weights
            exploit_indices = random.choices(
                range(len(exploit_candidates)),
                weights=probs,
                k=min(exploit_count, len(exploit_candidates))
            )
            # Deduplicate while preserving order
            seen = set()
            exploit_selected = []
            for idx in exploit_indices:
                if idx not in seen:
                    seen.add(idx)
                    exploit_selected.append(exploit_candidates[idx])
            exploit_selected = exploit_selected[:exploit_count]
        else:
            exploit_selected = []

        # Exploration: random sample from remaining candidates
        remaining = [c for i, c in enumerate(candidates) if i not in seen] if 'seen' in locals() else candidates
        explore_selected = random.sample(
            remaining,
            min(explore_count, len(remaining))
        ) if remaining else []

        return exploit_selected + explore_selected

    def _get_match_reasons(
        self,
        profile_a: Profile,
        profile_b: Profile,
        pair_score: PairScore,
    ) -> List[str]:
        """Generate human-readable match reasons."""
        reasons = []

        # Score-based reason
        if pair_score.simulation_score is not None:
            reasons.append(f"{pair_score.simulation_score:.0f}% long-term compatibility")
        else:
            reasons.append(f"{pair_score.taste_score:.0f}% taste compatibility")

        # Shared interests
        freq_a = self.matching_service.profile_service.profile_to_frequency_dict(profile_a)
        freq_b = self.matching_service.profile_service.profile_to_frequency_dict(profile_b)

        shared_categories = []
        for cat in self.matching_service.profile_service.TASTE_DIMENSIONS:
            items_a = set(freq_a.get(cat, {}).keys())
            items_b = set(freq_b.get(cat, {}).keys())
            if items_a & items_b:
                shared_categories.append(cat.replace("_", " "))

        if shared_categories:
            if len(shared_categories) <= 3:
                reasons.append(f"Shared interests: {', '.join(shared_categories)}")
            else:
                reasons.append(f"Shared interests: {', '.join(shared_categories[:3])} and {len(shared_categories) - 3} more")

        return reasons[:3]  # Limit to top 3 reasons

    async def _ensure_pair_scores(self, user_id: str) -> None:
        """Compute pair scores for user with all eligible candidates if not already computed."""
        uid = UUID(user_id)

        # Get user's preferences for filtering
        pref_service = PreferenceService(self.session)
        prefs = await pref_service.get_preferences(user_id)

        # Build exclusion set
        excluded = {uid}

        # Add swiped users
        swiped_result = await self.session.execute(
            select(Swipe.swiped_id).where(Swipe.swiper_id == uid)
        )
        excluded.update(r[0] for r in swiped_result.all())

        # Add blocked users (both directions)
        blocked_result = await self.session.execute(
            select(Block.blocked_id).where(Block.blocker_id == uid)
        )
        excluded.update(r[0] for r in blocked_result.all())

        blocked_by_result = await self.session.execute(
            select(Block.blocker_id).where(Block.blocked_id == uid)
        )
        excluded.update(r[0] for r in blocked_by_result.all())

        # Add matched users
        matches_a = await self.session.execute(
            select(Match.user_b_id).where(Match.user_a_id == uid)
        )
        excluded.update(r[0] for r in matches_a.all())

        matches_b = await self.session.execute(
            select(Match.user_a_id).where(Match.user_b_id == uid)
        )
        excluded.update(r[0] for r in matches_b.all())

        # Get candidates who have profiles but no pair score yet
        query = (
            select(User, Profile)
            .join(Profile, Profile.user_id == User.id)
            .outerjoin(
                PairScore,
                or_(
                    and_(PairScore.user_a_id == uid, PairScore.user_b_id == User.id),
                    and_(PairScore.user_b_id == uid, PairScore.user_a_id == User.id),
                )
            )
            .where(User.id.notin_(excluded))
            .where(User.is_active == True)
            .where(PairScore.id.is_(None))  # Only users without pair score
        )

        # Apply preferences filter
        if prefs:
            if "everyone" not in prefs.genders_of_interest:
                query = query.where(User.gender.in_(prefs.genders_of_interest))
            query = query.where(User.age >= prefs.min_age)
            query = query.where(User.age <= prefs.max_age)
            if prefs.cities_of_interest:
                query = query.where(User.city.in_(prefs.cities_of_interest))

        result = await self.session.execute(query)
        candidates = list(result.all())

        # Compute pair scores for candidates without them
        for user, profile in candidates:
            try:
                await self.matching_service.get_or_create_pair_score(user_id, str(user.id))
            except Exception as e:
                print(f"Error computing pair score for {user_id}-{user.id}: {e}")

        await self.session.commit()

    async def get_feed(
        self,
        user_id: str,
        limit: int = 20,
        cursor: Optional[str] = None,
    ) -> FeedResponse:
        """Get personalized feed for user."""
        # Ensure pair scores exist for this user with all eligible candidates
        await self._ensure_pair_scores(user_id)

        # Get candidates with scores (now includes is_super_liked flag)
        candidates = await self.matching_service.get_candidates_for_feed(
            user_id, limit=limit * 3
        )

        # Apply rank-weighted sampling
        sampled = self._rank_weighted_sample(
            candidates,
            count=limit,
            exploration_share=settings.FEED_EXPLORATION_SHARE,
        )

        # Build feed items
        items = []
        for user, profile, pair_score, is_super_liked in sampled:
            user_public = UserProfilePublic(
                id=str(user.id),
                display_name=user.display_name,
                age=user.age,
                city=user.city,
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

            reasons = self._get_match_reasons(profile, profile, pair_score)

            item = FeedItem(
                user=user_public,
                profile=profile_resp,
                taste_score=pair_score.taste_score,
                simulation_score=pair_score.simulation_score,
                simulation_ci_low=pair_score.simulation_ci_low,
                simulation_ci_high=pair_score.simulation_ci_high,
                is_provisional=pair_score.is_provisional,
                match_reasons=reasons,
            )
            # Add super_like flag to item for frontend
            item.super_like = is_super_liked
            items.append(item)

        # Simple cursor pagination (using last item's user_id)
        next_cursor = str(items[-1].user.id) if len(items) == limit else None
        has_more = next_cursor is not None

        return FeedResponse(
            items=items,
            next_cursor=next_cursor,
            has_more=has_more,
            total_count=len(candidates),
        )