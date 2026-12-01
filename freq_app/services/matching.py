"""Matching service - Stage 1 (taste) + Stage 2 (simulation) compatibility scoring."""
import hashlib
from typing import Optional, List, Tuple, Dict, Any
from uuid import UUID
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.emotional import EmotionalProfile
from freq_app.models.preference import Preference
from freq_app.models.swipe import Swipe, SwipeDirection
from freq_app.models.block import Block
from freq_app.models.match import Match
from freq_app.models.pair_score import PairScore
from freq_app.services.profile import ProfileService
from freq_app.services.emotional import EmotionalProfileService
from freq_app.services.preference import PreferenceService


class MatchingService:
    """Compute and cache compatibility scores between users.

    Stage 1: Taste compatibility (fast, always available)
    Stage 2: Full 90-day simulation (async, cached)
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.profile_service = ProfileService(session)
        self.emotional_service = EmotionalProfileService(session)
        self.preference_service = PreferenceService(session)

    async def get_or_create_pair_score(
        self,
        user1_id: str,
        user2_id: str,
        force_refresh: bool = False,
    ) -> PairScore:
        """Get existing pair score or create new one."""
        user_a_id, user_b_id = PairScore.canonical_order(UUID(user1_id), UUID(user2_id))

        # Check existing score
        result = await self.session.execute(
            select(PairScore).where(
                and_(
                    PairScore.user_a_id == user_a_id,
                    PairScore.user_b_id == user_b_id,
                )
            )
        )
        existing = result.scalar_one_or_none()

        # Get current input hashes
        profile_a = await self.profile_service.get_profile(str(user_a_id))
        profile_b = await self.profile_service.get_profile(str(user_b_id))
        emotional_a = await self.emotional_service.get_emotional_profile(str(user_a_id))
        emotional_b = await self.emotional_service.get_emotional_profile(str(user_b_id))

        if not profile_a or not profile_b:
            raise ValueError("Both users must have taste profiles")

        profile_a_hash = profile_a.input_hash
        profile_b_hash = profile_b.input_hash
        emotional_a_hash = emotional_a.input_hash if emotional_a else "none"
        emotional_b_hash = emotional_b.input_hash if emotional_b else "none"

        # Check if existing score is still valid
        if existing and not force_refresh:
            if (existing.profile_a_hash == profile_a_hash and
                existing.profile_b_hash == profile_b_hash and
                existing.emotional_a_hash == emotional_a_hash and
                existing.emotional_b_hash == emotional_b_hash):
                return existing

        # Compute Stage 1: Taste score
        taste_score = await self._compute_taste_score(profile_a, profile_b)

        # Create or update pair score
        if existing:
            existing.taste_score = taste_score
            existing.profile_a_hash = profile_a_hash
            existing.profile_b_hash = profile_b_hash
            existing.emotional_a_hash = emotional_a_hash
            existing.emotional_b_hash = emotional_b_hash
            existing.is_provisional = True  # Will be updated when simulation runs
            pair_score = existing
        else:
            pair_score = PairScore(
                user_a_id=user_a_id,
                user_b_id=user_b_id,
                profile_a_hash=profile_a_hash,
                profile_b_hash=profile_b_hash,
                emotional_a_hash=emotional_a_hash,
                emotional_b_hash=emotional_b_hash,
                taste_score=taste_score,
                is_provisional=True,
            )
            self.session.add(pair_score)

        await self.session.flush()
        await self.session.refresh(pair_score)

        # Stage 2: Simulation (async, only if both have emotional profiles)
        # In production, this is queued to a background worker.
        # We do NOT run it synchronously here - the worker handles it.
        # The pair_score remains provisional (is_provisional=True) until the worker processes it.

        return pair_score

    async def _compute_taste_score(self, profile_a: Profile, profile_b: Profile) -> float:
        """Compute taste compatibility score (0-100).

        Uses the 10-dimension mutual preference weighting algorithm.
        """
        freq_a = self.profile_service.profile_to_frequency_dict(profile_a)
        freq_b = self.profile_service.profile_to_frequency_dict(profile_b)

        if not freq_a or not freq_b:
            return 0.0

        # Use the Frequency song_compatibility logic adapted for all dimensions
        # For each dimension, compute mutual affinity overlap
        total_score = 0.0
        dimension_count = 0

        for dim in self.profile_service.TASTE_DIMENSIONS:
            items_a = freq_a.get(dim, {})
            items_b = freq_b.get(dim, {})

            if not items_a or not items_b:
                continue

            # Mutual affinity: for each item both have, multiply affinities
            common_items = set(items_a.keys()) & set(items_b.keys())
            if not common_items:
                continue

            dim_score = 0.0
            for item in common_items:
                dim_score += items_a[item] * items_b[item]

            # Normalize by max possible (number of common items)
            max_possible = len(common_items)
            if max_possible > 0:
                dim_score = (dim_score / max_possible) * 100
                total_score += dim_score
                dimension_count += 1

        if dimension_count == 0:
            return 0.0

        return round(total_score / dimension_count, 1)

    async def _run_simulation_stage2(
        self,
        pair_score: PairScore,
        emotional_a: EmotionalProfile,
        emotional_b: EmotionalProfile,
        num_runs: Optional[int] = None,
    ) -> None:
        """Run the 90-day Frequency simulation for a pair.

        This is the heavy computation - in production would be a background job.
        """
        from frequency.simulation import run_batch_simulation
        from frequency.simulation.config import SimulationConfig
        from frequency.emotional import VirtualPerson

        try:
            # Get taste profiles
            profile_a = await self.profile_service.get_profile(pair_score.user_a_id)
            profile_b = await self.profile_service.get_profile(pair_score.user_b_id)

            if not profile_a or not profile_b:
                raise ValueError("Missing taste profiles for simulation")

            # Convert to Frequency models
            freq_profile_a = self.profile_service.profile_to_frequency_userprofile(profile_a)
            freq_profile_b = self.profile_service.profile_to_frequency_userprofile(profile_b)
            freq_emotional_a = self.emotional_service.profile_to_frequency_emotional_profile(emotional_a)
            freq_emotional_b = self.emotional_service.profile_to_frequency_emotional_profile(emotional_b)

            # Create VirtualPerson objects using the proper factory method
            person_a = VirtualPerson.from_profiles(freq_profile_a, freq_emotional_a)
            person_b = VirtualPerson.from_profiles(freq_profile_b, freq_emotional_b)

            # Run batch simulation with config
            simulation_runs = num_runs or settings.STAGE2_SIMULATION_RUNS
            config = SimulationConfig(
                num_runs=simulation_runs,
                seed=settings.SIMULATION_SEED,
            )

            result = run_batch_simulation(
                person_a,
                person_b,
                freq_profile_a,
                freq_profile_b,
                config,
            )

            # Update pair score
            pair_score.simulation_score = round(result.good_percent * 100, 1)
            pair_score.simulation_ci_low = round(result.wilson_ci_low * 100, 1)
            pair_score.simulation_ci_high = round(result.wilson_ci_high * 100, 1)
            pair_score.simulation_runs = result.total_runs
            pair_score.simulation_seed = config.seed
            pair_score.is_provisional = False

            await self.session.flush()

        except Exception as e:
            # Log error but don't fail - keep provisional taste score
            import traceback
            print(f"Simulation failed for pair {pair_score.id}: {e}")
            traceback.print_exc()
            pair_score.is_provisional = True
            await self.session.flush()

    async def recompute_all_scores_for_user(self, user_id: str) -> int:
        """Recompute all pair scores involving a user (after profile update)."""
        uid = UUID(user_id)
        # Get all other users
        result = await self.session.execute(
            select(User.id).where(User.id != uid)
        )
        other_users = [row[0] for row in result.all()]

        count = 0
        for other_id in other_users:
            try:
                await self.get_or_create_pair_score(user_id, str(other_id), force_refresh=True)
                count += 1
            except Exception as e:
                print(f"Failed to recompute score for {user_id}-{other_id}: {e}")

        return count

    async def get_candidates_for_feed(
        self,
        user_id: str,
        limit: int = 50,
        exclude_ids: Optional[List[str]] = None,
    ) -> List[Tuple[User, Profile, PairScore]]:
        """Get candidate users for feed with precomputed scores.

        Returns users ordered by simulation_score (desc), then taste_score.
        Super-liked users by the current user are boosted to the top.
        Excludes: already swiped, blocked, matched, self.
        """
        if exclude_ids is None:
            exclude_ids = []

        uid = UUID(user_id)

        # Get user's preferences
        prefs = await self.preference_service.get_preferences(user_id)

        # Build exclusion set (as UUIDs)
        excluded = {UUID(eid) for eid in exclude_ids}
        excluded.add(uid)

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

        # Get candidates with scores
        # Join users -> profiles -> pair_scores
        query = (
            select(User, Profile, PairScore, Swipe.direction)
            .join(Profile, Profile.user_id == User.id)
            .join(
                PairScore,
                or_(
                    and_(PairScore.user_a_id == uid, PairScore.user_b_id == User.id),
                    and_(PairScore.user_b_id == uid, PairScore.user_a_id == User.id),
                )
            )
            .outerjoin(
                Swipe,
                and_(
                    Swipe.swiper_id == uid,
                    Swipe.swiped_id == User.id,
                    Swipe.direction == SwipeDirection.SUPER,
                )
            )
            .where(User.id.notin_(excluded))
            .where(User.is_active == True)
        )

        # Apply preferences filter
        if prefs:
            if "everyone" not in prefs.genders_of_interest:
                query = query.where(User.gender.in_(prefs.genders_of_interest))
            # Filter by age using age column
            query = query.where(User.age >= prefs.min_age)
            query = query.where(User.age <= prefs.max_age)
            if prefs.cities_of_interest:
                query = query.where(User.city.in_(prefs.cities_of_interest))

        # Order by: super liked first (Swipe.direction is not null), then best score
        query = query.order_by(
            Swipe.direction.desc().nullslast(),  # Super likes at top
            PairScore.simulation_score.desc().nullslast(),
            PairScore.taste_score.desc(),
        ).limit(limit * 3)  # Get extra for exploration sampling

        result = await self.session.execute(query)
        # Return User, Profile, PairScore, is_super_liked
        return [(row[0], row[1], row[2], row[3] is not None) for row in result.all()]