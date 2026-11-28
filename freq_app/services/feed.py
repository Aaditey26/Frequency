"""Feed service - rank-weighted sampling with exploration."""
import random
from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.pair_score import PairScore
from freq_app.schemas.feed import FeedItem, FeedResponse
from freq_app.schemas.user import UserProfilePublic
from freq_app.schemas.profile import ProfileResponse
from freq_app.services.matching import MatchingService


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

    async def get_feed(
        self,
        user_id: str,
        limit: int = 20,
        cursor: Optional[str] = None,
    ) -> FeedResponse:
        """Get personalized feed for user."""
        # Get candidates with scores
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
        for user, profile, pair_score in sampled:
            user_public = UserProfilePublic(
                id=str(user.id),
                first_name=user.first_name,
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

            reasons = self._get_match_reasons(profile, profile, pair_score)  # Note: would need both profiles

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