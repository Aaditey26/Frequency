"""
Background worker for Stage 2 simulation (90-day relationship simulation).

This worker runs incrementally, processing pairs that need simulation scores.
It prioritizes pairs for active users and never blocks API requests.
"""
import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime, timedelta

from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.core.database import AsyncSessionLocal
from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.emotional import EmotionalProfile
from freq_app.models.pair_score import PairScore
from freq_app.models.swipe import Swipe
from freq_app.models.match import Match
from freq_app.models.block import Block
from freq_app.services.matching import MatchingService
from freq_app.services.profile import ProfileService
from freq_app.services.emotional import EmotionalProfileService

logger = logging.getLogger(__name__)


@dataclass
class WorkerConfig:
    """Configuration for the simulation worker."""
    # Number of pairs to process per batch
    batch_size: int = 20
    # Max simulation runs per pair (demo/seed: 50, production: 200)
    simulation_runs: int = 50
    # Interval between batches (seconds)
    batch_interval: float = 1.0
    # Priority: process pairs for users active in last N days
    active_user_days: int = 7
    # Max time to spend per batch (seconds) - to avoid blocking
    max_batch_time: float = 30.0
    # Shortlist K for Stage 1 (top pairs to consider for Stage 2)
    shortlist_k: int = 20


class SimulationWorker:
    """Background worker for running Stage 2 simulations."""

    def __init__(self, config: Optional[WorkerConfig] = None):
        self.config = config or WorkerConfig()
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self.stats = {
            "pairs_processed": 0,
            "pairs_failed": 0,
            "total_time": 0.0,
            "start_time": None,
        }

    async def start(self):
        """Start the worker loop."""
        if self._running:
            return
        self._running = True
        self.stats["start_time"] = time.time()
        self._task = asyncio.create_task(self._run_loop())
        logger.info("Simulation worker started")

    async def stop(self):
        """Stop the worker loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Simulation worker stopped")

    async def _run_loop(self):
        """Main worker loop - processes batches of pairs."""
        while self._running:
            try:
                await self._process_batch()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Worker batch error: {e}")
                self.stats["pairs_failed"] += 1

            # Wait before next batch
            await asyncio.sleep(self.config.batch_interval)

    async def _process_batch(self):
        """Process a single batch of pairs needing simulation."""
        batch_start = time.time()

        async with AsyncSessionLocal() as session:
            # Find pairs that need Stage 2 simulation
            pairs = await self._get_pairs_needing_simulation(session)

            if not pairs:
                return

            # Limit batch size
            pairs = pairs[:self.config.batch_size]

            matching_service = MatchingService(session)
            matching_service.profile_service = ProfileService(session)
            matching_service.emotional_service = EmotionalProfileService(session)

            for pair_score in pairs:
                if not self._running:
                    break

                # Check time budget
                if time.time() - batch_start > self.config.max_batch_time:
                    logger.warning(f"Batch time budget exceeded, processed {self.stats['pairs_processed']} pairs")
                    break

                # Fetch emotional profiles for this pair
                emotional_a = await matching_service.emotional_service.get_emotional_profile(str(pair_score.user_a_id))
                emotional_b = await matching_service.emotional_service.get_emotional_profile(str(pair_score.user_b_id))

                if not emotional_a or not emotional_b:
                    logger.warning(f"Missing emotional profiles for pair {pair_score.id}")
                    continue

                try:
                    pair_start = time.time()
                    await matching_service._run_simulation_stage2(
                        pair_score,
                        emotional_a,
                        emotional_b,
                    )
                    pair_time = time.time() - pair_start
                    self.stats["pairs_processed"] += 1
                    self.stats["total_time"] += pair_time
                    logger.debug(f"Simulated pair {pair_score.id} in {pair_time:.2f}s")
                except Exception as e:
                    logger.error(f"Failed to simulate pair {pair_score.id}: {e}")
                    self.stats["pairs_failed"] += 1

            await session.commit()

    async def _get_pairs_needing_simulation(self, session: AsyncSession) -> List[PairScore]:
        """Get pairs that need Stage 2 simulation, prioritized by user activity."""

        from sqlalchemy.orm import aliased
        EmotionalProfileA = aliased(EmotionalProfile)
        EmotionalProfileB = aliased(EmotionalProfile)

        # Subquery for active users (swiped in last N days)
        active_since = datetime.now(timezone.utc) - timedelta(days=self.config.active_user_days)
        active_users_subq = (
            select(Swipe.swiper_id)
            .where(Swipe.created_at >= active_since)
            .distinct()
            .subquery()
        )

        # Check if there are any active users
        active_count = await session.execute(
            select(func.count()).select_from(active_users_subq)
        )
        has_active_users = active_count.scalar() > 0

        # Build query: provisional pairs with emotional profiles
        # If active users exist, prioritize them; otherwise process all
        if has_active_users:
            query = (
                select(PairScore)
                .join(EmotionalProfileA, EmotionalProfileA.user_id == PairScore.user_a_id)
                .join(EmotionalProfileB, EmotionalProfileB.user_id == PairScore.user_b_id)
                .where(PairScore.is_provisional == True)
                .where(
                    or_(
                        PairScore.user_a_id.in_(select(active_users_subq.c.swiper_id)),
                        PairScore.user_b_id.in_(select(active_users_subq.c.swiper_id)),
                    )
                )
                .order_by(PairScore.taste_score.desc())
                .limit(self.config.batch_size)
            )
        else:
            # No active users - process all provisional pairs with emotional profiles
            # Limit to shortlist K per user concept by ordering and limiting
            query = (
                select(PairScore)
                .join(EmotionalProfileA, EmotionalProfileA.user_id == PairScore.user_a_id)
                .join(EmotionalProfileB, EmotionalProfileB.user_id == PairScore.user_b_id)
                .where(PairScore.is_provisional == True)
                .order_by(PairScore.taste_score.desc())
                .limit(self.config.shortlist_k * 2)
            )

        result = await session.execute(query)
        return list(result.scalars().all())

    def get_stats(self) -> dict:
        """Get worker statistics."""
        elapsed = time.time() - self.stats["start_time"] if self.stats["start_time"] else 0
        return {
            "running": self._running,
            "pairs_processed": self.stats["pairs_processed"],
            "pairs_failed": self.stats["pairs_failed"],
            "avg_time_per_pair": self.stats["total_time"] / max(1, self.stats["pairs_processed"]),
            "elapsed_time": elapsed,
            "projected_200_users": self._project_200_users(),
        }

    def _project_200_users(self) -> dict:
        """Project time for 200-user seed (19,900 pairs)."""
        avg_time = self.stats["total_time"] / max(1, self.stats["pairs_processed"])
        total_pairs = 200 * 199 // 2  # 19,900 pairs
        # With shortlist K=20, we only simulate top ~20 pairs per user = ~2,000 pairs
        shortlist_pairs = 200 * 20
        return {
            "total_pairs": total_pairs,
            "shortlist_pairs": shortlist_pairs,
            "estimated_time_seconds": avg_time * shortlist_pairs,
            "estimated_time_minutes": (avg_time * shortlist_pairs) / 60,
        }


async def run_simulation_worker_once(
    session: AsyncSession,
    config: Optional[WorkerConfig] = None,
) -> int:
    """
    Run one batch of simulations synchronously.
    Useful for testing and seeding.
    """
    cfg = config or WorkerConfig()
    matching_service = MatchingService(session)
    matching_service.profile_service = ProfileService(session)
    matching_service.emotional_service = EmotionalProfileService(session)

    # Get pairs needing simulation
    pairs = await _get_pairs_needing_simulation(session, cfg)

    processed = 0
    for pair_score in pairs[:cfg.batch_size]:
        # Fetch emotional profiles for this pair
        emotional_a = await matching_service.emotional_service.get_emotional_profile(str(pair_score.user_a_id))
        emotional_b = await matching_service.emotional_service.get_emotional_profile(str(pair_score.user_b_id))

        if not emotional_a or not emotional_b:
            logger.warning(f"Missing emotional profiles for pair {pair_score.id}")
            continue

        try:
            await matching_service._run_simulation_stage2(
                pair_score,
                emotional_a,
                emotional_b,
                num_runs=cfg.simulation_runs,
            )
            processed += 1
        except Exception as e:
            logger.error(f"Failed to simulate pair {pair_score.id}: {e}")

    await session.commit()
    return processed


async def _get_pairs_needing_simulation(
    session: AsyncSession,
    config: WorkerConfig,
) -> List[PairScore]:
    """Get pairs needing simulation (for one-off runs)."""
    from datetime import timezone
    from sqlalchemy.orm import aliased

    active_since = datetime.now(timezone.utc) - timedelta(days=config.active_user_days)

    active_users_subq = (
        select(Swipe.swiper_id)
        .where(Swipe.created_at >= active_since)
        .distinct()
        .subquery()
    )

    # Check if there are any active users
    active_count = await session.execute(
        select(func.count()).select_from(active_users_subq)
    )
    has_active_users = active_count.scalar() > 0

    # Aliases for joining emotional_profiles twice
    EmotionalProfileA = aliased(EmotionalProfile)
    EmotionalProfileB = aliased(EmotionalProfile)

    # Build query: provisional pairs with emotional profiles
    if has_active_users:
        query = (
            select(PairScore)
            .join(EmotionalProfileA, EmotionalProfileA.user_id == PairScore.user_a_id)
            .join(EmotionalProfileB, EmotionalProfileB.user_id == PairScore.user_b_id)
            .where(PairScore.is_provisional == True)
            .where(
                or_(
                    PairScore.user_a_id.in_(select(active_users_subq.c.swiper_id)),
                    PairScore.user_b_id.in_(select(active_users_subq.c.swiper_id)),
                )
            )
            .order_by(PairScore.taste_score.desc())
            .limit(config.batch_size)
        )
    else:
        # No active users - process all provisional pairs with emotional profiles
        query = (
            select(PairScore)
            .join(EmotionalProfileA, EmotionalProfileA.user_id == PairScore.user_a_id)
            .join(EmotionalProfileB, EmotionalProfileB.user_id == PairScore.user_b_id)
            .where(PairScore.is_provisional == True)
            .order_by(PairScore.taste_score.desc())
            .limit(config.shortlist_k * 2)
        )

    result = await session.execute(query)
    return list(result.scalars().all())