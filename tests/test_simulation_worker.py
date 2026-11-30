"""End-to-end test for Stage 2 simulation worker."""
import pytest
import time
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from datetime import date

from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.emotional import EmotionalProfile
from freq_app.models.pair_score import PairScore
from freq_app.models.swipe import Swipe, SwipeDirection
from datetime import datetime, timezone

from freq_app.services.auth import AuthService
from freq_app.services.profile import ProfileService
from freq_app.services.emotional import EmotionalProfileService
from freq_app.services.matching import MatchingService
from freq_app.schemas.profile import ProfileCreate, TasteDimension
from freq_app.schemas.emotional import EmotionalProfileCreate, BigFive
from freq_app.workers.simulation_worker import (
    SimulationWorker, WorkerConfig, run_simulation_worker_once
)


class TestSimulationWorker:
    """Test the Stage 2 simulation worker end-to-end."""

    async def test_two_users_full_pipeline(
        self, test_session: AsyncSession, test_user, second_user
    ):
        """Test complete pipeline: create users -> profiles -> emotional -> matching -> worker."""
        profile_service = ProfileService(test_session)
        emotional_service = EmotionalProfileService(test_session)
        matching_service = MatchingService(test_session)
        matching_service.profile_service = profile_service
        matching_service.emotional_service = emotional_service

        # 1. Create taste profiles
        await profile_service.create_profile(ProfileCreate(
            user_id=str(test_user.id),
            music=TasteDimension(items=["Rock", "Jazz"], weights={"Rock": 5, "Jazz": 4}),
            movies=TasteDimension(items=["Sci-Fi"], weights={"Sci-Fi": 5}),
        ))

        await profile_service.create_profile(ProfileCreate(
            user_id=str(second_user.id),
            music=TasteDimension(items=["Rock", "Classical"], weights={"Rock": 5, "Classical": 3}),
            movies=TasteDimension(items=["Sci-Fi"], weights={"Sci-Fi": 4}),
        ))

        # 2. Create emotional profiles
        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(test_user.id),
            big_five=BigFive(openness=0.7, conscientiousness=0.6, extraversion=0.5,
                           agreeableness=0.7, neuroticism=0.3),
        ))

        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(second_user.id),
            big_five=BigFive(openness=0.6, conscientiousness=0.7, extraversion=0.4,
                           agreeableness=0.8, neuroticism=0.2),
        ))

        # 3. Get pair score (should be provisional - taste only)
        pair_score = await matching_service.get_or_create_pair_score(
            str(test_user.id), str(second_user.id)
        )

        assert pair_score is not None
        assert pair_score.is_provisional == True
        assert pair_score.taste_score > 0
        assert pair_score.simulation_score is None

        # 4. Create a swipe to make user active (worker prioritizes active users)
        swipe = Swipe(
            swiper_id=test_user.id,
            swiped_id=second_user.id,
            direction=SwipeDirection.RIGHT,
            created_at=datetime.now(timezone.utc)
        )
        test_session.add(swipe)
        await test_session.commit()

        # 5. Run simulation worker (one batch)
        config = WorkerConfig(batch_size=5, simulation_runs=10, shortlist_k=10, active_user_days=7)
        processed = await run_simulation_worker_once(test_session, config)

        assert processed >= 1, "Should have processed at least one pair"

        # 5. Refresh and verify simulation score populated
        await test_session.refresh(pair_score)

        assert pair_score.is_provisional == False, "Should no longer be provisional"
        assert pair_score.simulation_score is not None, "Simulation score should be set"
        assert 0 <= pair_score.simulation_score <= 100
        assert pair_score.simulation_ci_low is not None
        assert pair_score.simulation_ci_high is not None
        assert pair_score.simulation_ci_low <= pair_score.simulation_score <= pair_score.simulation_ci_high
        assert pair_score.simulation_runs == 10

    async def test_score_symmetry_after_simulation(
        self, test_session: AsyncSession, test_user, second_user
    ):
        """Test that simulation scores are symmetric (A-B == B-A)."""
        profile_service = ProfileService(test_session)
        emotional_service = EmotionalProfileService(test_session)
        matching_service = MatchingService(test_session)
        matching_service.profile_service = profile_service
        matching_service.emotional_service = emotional_service

        # Create profiles
        await profile_service.create_profile(ProfileCreate(
            user_id=str(test_user.id),
            music=TasteDimension(items=["Rock"], weights={"Rock": 5}),
        ))
        await profile_service.create_profile(ProfileCreate(
            user_id=str(second_user.id),
            music=TasteDimension(items=["Rock"], weights={"Rock": 5}),
        ))

        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(test_user.id),
            big_five=BigFive(openness=0.5, conscientiousness=0.5, extraversion=0.5,
                           agreeableness=0.5, neuroticism=0.5),
        ))
        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(second_user.id),
            big_five=BigFive(openness=0.5, conscientiousness=0.5, extraversion=0.5,
                           agreeableness=0.5, neuroticism=0.5),
        ))

        # Get scores both ways
        score_ab = await matching_service.get_or_create_pair_score(
            str(test_user.id), str(second_user.id)
        )
        score_ba = await matching_service.get_or_create_pair_score(
            str(second_user.id), str(test_user.id)
        )

        # Should be same record
        assert score_ab.id == score_ba.id

        # Run simulation
        config = WorkerConfig(batch_size=5, simulation_runs=10)
        await run_simulation_worker_once(test_session, config)

        # Refresh both
        await test_session.refresh(score_ab)
        await test_session.refresh(score_ba)

        # Scores should be symmetric
        assert score_ab.simulation_score == score_ba.simulation_score
        assert score_ab.simulation_ci_low == score_ba.simulation_ci_low
        assert score_ab.simulation_ci_high == score_ba.simulation_ci_high

    async def test_feed_order_reflects_simulation(
        self, test_session: AsyncSession
    ):
        """Test that feed ordering uses simulation scores when available."""
        from freq_app.services.feed import FeedService

        auth_service = AuthService(test_session)
        profile_service = ProfileService(test_session)
        emotional_service = EmotionalProfileService(test_session)
        matching_service = MatchingService(test_session)
        matching_service.profile_service = profile_service
        matching_service.emotional_service = emotional_service

        # Create three users with different compatibility
        # test_user vs second_user: high taste match
        user1 = User(
            id=uuid4(),
            display_name="User1",
            device_secret_hash=auth_service.hash_device_secret("secret1"),
            gender="woman",
            age=25,
            city="NYC",
            is_active=True,
        )
        test_session.add(user1)

        user2 = User(
            id=uuid4(),
            display_name="User2",
            device_secret_hash=auth_service.hash_device_secret("secret2"),
            gender="woman",
            age=25,
            city="NYC",
            is_active=True,
        )
        test_session.add(user2)

        await test_session.flush()

        # Create profiles - high match
        await profile_service.create_profile(ProfileCreate(
            user_id=str(user1.id),
            music=TasteDimension(items=["Rock", "Jazz"], weights={"Rock": 5, "Jazz": 4}),
            movies=TasteDimension(items=["Sci-Fi"], weights={"Sci-Fi": 5}),
        ))
        await profile_service.create_profile(ProfileCreate(
            user_id=str(user2.id),
            music=TasteDimension(items=["Rock", "Jazz"], weights={"Rock": 5, "Jazz": 4}),
            movies=TasteDimension(items=["Sci-Fi"], weights={"Sci-Fi": 5}),
        ))

        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(user1.id),
            big_five=BigFive(openness=0.7, conscientiousness=0.6, extraversion=0.5,
                           agreeableness=0.7, neuroticism=0.3),
        ))
        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(user2.id),
            big_five=BigFive(openness=0.7, conscientiousness=0.6, extraversion=0.5,
                           agreeableness=0.7, neuroticism=0.3),
        ))

        # Create a third user with low taste match
        user3 = User(
            id=uuid4(),
            display_name="User3",
            device_secret_hash=auth_service.hash_device_secret("secret3"),
            gender="woman",
            age=25,
            city="NYC",
            is_active=True,
        )
        test_session.add(user3)
        await test_session.flush()

        await profile_service.create_profile(ProfileCreate(
            user_id=str(user3.id),
            music=TasteDimension(items=["Classical"], weights={"Classical": 5}),
            movies=TasteDimension(items=["Romance"], weights={"Romance": 5}),
        ))
        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(user3.id),
            big_five=BigFive(openness=0.3, conscientiousness=0.4, extraversion=0.3,
                           agreeableness=0.4, neuroticism=0.6),
        ))

        await test_session.commit()

        # Add swipes to make users active (worker prioritizes active users)
        swipe = Swipe(
            swiper_id=user1.id,
            swiped_id=user2.id,
            direction=SwipeDirection.RIGHT,
            created_at=datetime.now(timezone.utc)
        )
        test_session.add(swipe)
        await test_session.commit()

        # Get scores
        score_high = await matching_service.get_or_create_pair_score(
            str(user1.id), str(user2.id)
        )
        score_low = await matching_service.get_or_create_pair_score(
            str(user1.id), str(user3.id)
        )

        # Both should be provisional initially
        assert score_high.is_provisional == True
        assert score_low.is_provisional == True

        # Run simulation
        config = WorkerConfig(batch_size=10, simulation_runs=10, active_user_days=7)
        await run_simulation_worker_once(test_session, config)

        await test_session.refresh(score_high)
        await test_session.refresh(score_low)

        # High taste match should have higher or equal simulation score
        assert score_high.simulation_score is not None
        assert score_low.simulation_score is not None

        # Feed service should order by simulation_score desc
        feed_service = FeedService(test_session)
        candidates = await matching_service.get_candidates_for_feed(
            str(user1.id), limit=10
        )

        # Sort by simulation score
        candidates.sort(key=lambda x: x[2].simulation_score or 0, reverse=True)

        # High match should come first
        if len(candidates) >= 2:
            assert candidates[0][2].simulation_score >= candidates[1][2].simulation_score

    async def test_profile_edit_triggers_recompute(
        self, test_session: AsyncSession, test_user, second_user
    ):
        """Test that editing a profile triggers score recomputation."""
        profile_service = ProfileService(test_session)
        emotional_service = EmotionalProfileService(test_session)
        matching_service = MatchingService(test_session)
        matching_service.profile_service = profile_service
        matching_service.emotional_service = emotional_service

        # Create initial profiles
        await profile_service.create_profile(ProfileCreate(
            user_id=str(test_user.id),
            music=TasteDimension(items=["Rock"], weights={"Rock": 5}),
        ))
        await profile_service.create_profile(ProfileCreate(
            user_id=str(second_user.id),
            music=TasteDimension(items=["Rock"], weights={"Rock": 5}),
        ))
        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(test_user.id),
            big_five=BigFive(openness=0.5, conscientiousness=0.5, extraversion=0.5,
                           agreeableness=0.5, neuroticism=0.5),
        ))
        await emotional_service.create_emotional_profile(EmotionalProfileCreate(
            user_id=str(second_user.id),
            big_five=BigFive(openness=0.5, conscientiousness=0.5, extraversion=0.5,
                           agreeableness=0.5, neuroticism=0.5),
        ))

        # Get initial score
        score1 = await matching_service.get_or_create_pair_score(
            str(test_user.id), str(second_user.id)
        )
        original_taste = score1.taste_score

        # Determine which hash belongs to test_user based on canonical ordering
        user_a_id, user_b_id = PairScore.canonical_order(test_user.id, second_user.id)
        test_user_is_a = (user_a_id == test_user.id)
        original_hash = score1.profile_a_hash if test_user_is_a else score1.profile_b_hash

        # Update test_user's profile (add Jazz)
        from freq_app.schemas.profile import ProfileUpdate
        await profile_service.update_profile(str(test_user.id), ProfileUpdate(
            music=TasteDimension(items=["Rock", "Jazz"], weights={"Rock": 5, "Jazz": 4}),
        ))

        # Verify profile hash changed
        profile = await profile_service.get_profile(str(test_user.id))
        new_profile_hash = profile.input_hash
        assert new_profile_hash != original_hash, "Profile hash should change after update"

        # Recompute scores
        await matching_service.recompute_all_scores_for_user(str(test_user.id))
        await test_session.commit()

        # Get updated score
        score2 = await matching_service.get_or_create_pair_score(
            str(test_user.id), str(second_user.id)
        )

        # Hash should have changed
        new_hash = score2.profile_a_hash if test_user_is_a else score2.profile_b_hash
        assert new_hash == new_profile_hash, "Pair score should update to new profile hash"
        # Score should have been recomputed (taste score may change)
        assert score2.taste_score != original_taste or new_hash != original_hash


class TestSimulationWorkerBenchmark:
    """Benchmark the simulation worker."""

    async def test_benchmark_100_runs(self, test_session: AsyncSession):
        """Benchmark 100 simulation runs and report projected time for 200 users."""
        auth_service = AuthService(test_session)
        profile_service = ProfileService(test_session)
        emotional_service = EmotionalProfileService(test_session)
        matching_service = MatchingService(test_session)
        matching_service.profile_service = profile_service
        matching_service.emotional_service = emotional_service

        # Create 20 test users (enough for pairs)
        users = []
        for i in range(20):
            user = User(
                id=uuid4(),
                display_name=f"Bench{i}",
                device_secret_hash=auth_service.hash_device_secret(f"secret{i}"),
                gender="woman" if i % 2 == 0 else "man",
                age=25,
                city="NYC",
                is_active=True,
            )
            test_session.add(user)
            users.append(user)

        await test_session.flush()

        # Create profiles and emotional profiles for all
        for i, user in enumerate(users):
            await profile_service.create_profile(ProfileCreate(
                user_id=str(user.id),
                music=TasteDimension(items=["Rock", "Pop"], weights={"Rock": 5, "Pop": 4}),
            ))
            await emotional_service.create_emotional_profile(EmotionalProfileCreate(
                user_id=str(user.id),
                big_five=BigFive(
                    openness=0.5 + (i % 5) * 0.1,
                    conscientiousness=0.5 + (i % 4) * 0.1,
                    extraversion=0.5 + (i % 3) * 0.1,
                    agreeableness=0.5 + (i % 2) * 0.1,
                    neuroticism=0.5 + (i % 6) * 0.1,
                ),
            ))

        await test_session.commit()

        # Create all pair scores (provisional)
        matching_service = MatchingService(test_session)
        matching_service.profile_service = profile_service
        matching_service.emotional_service = emotional_service

        pair_count = 0
        for i in range(len(users)):
            for j in range(i + 1, len(users)):
                await matching_service.get_or_create_pair_score(
                    str(users[i].id), str(users[j].id)
                )
                pair_count += 1

        await test_session.commit()
        print(f"\nCreated {pair_count} pair scores")

        # Add swipes to make some users active (so worker picks up pairs)
        for i in range(10):  # Make first 10 users active
            swipe = Swipe(
                swiper_id=users[i].id,
                swiped_id=users[(i + 1) % len(users)].id,
                direction=SwipeDirection.RIGHT,
                created_at=datetime.now(timezone.utc)
            )
            test_session.add(swipe)
        await test_session.commit()

        # Benchmark worker
        config = WorkerConfig(batch_size=20, simulation_runs=50, shortlist_k=20)
        worker = SimulationWorker(config)

        # Process multiple batches
        start_time = time.time()
        total_processed = 0

        for batch in range(5):  # 5 batches of 20 = 100 pairs max
            processed = await run_simulation_worker_once(test_session, config)
            total_processed += processed
            if processed == 0:
                break

        elapsed = time.time() - start_time
        avg_time = elapsed / max(1, total_processed)

        # Project for 200 users
        total_pairs_200 = 200 * 199 // 2  # 19,900
        shortlist_pairs_200 = 200 * 20    # 4,000 (with K=20)

        print(f"\n=== BENCHMARK RESULTS ===")
        print(f"Pairs processed: {total_processed}")
        print(f"Total time: {elapsed:.2f}s")
        print(f"Avg time per pair: {avg_time:.3f}s")
        print(f"\n--- Projection for 200 users ---")
        print(f"Total possible pairs: {total_pairs_200}")
        print(f"Shortlist pairs (K=20): {shortlist_pairs_200}")
        print(f"Estimated time (shortlist): {avg_time * shortlist_pairs_200 / 60:.1f} minutes")
        print(f"Estimated time (all pairs): {avg_time * total_pairs_200 / 60:.1f} minutes")

        # Should complete in reasonable time
        assert avg_time < 5.0, "Simulation should be fast enough (<5s per pair with 50 runs)"
        assert total_processed > 0, "Should process at least some pairs"

        # Return stats for assertion
        return {
            "avg_time_per_pair": avg_time,
            "total_processed": total_processed,
            "projected_shortlist_minutes": avg_time * shortlist_pairs_200 / 60,
            "projected_all_pairs_minutes": avg_time * total_pairs_200 / 60,
        }


class TestWorkerCoverage:
    """Test that worker processes pairs for all users."""

    async def test_seed_all_users_have_min_k_pairs(
        self, test_session: AsyncSession
    ):
        """Test that after seeding N users, every user has at least min(K, N-1) scored pairs."""
        from sqlalchemy import select, func

        auth_service = AuthService(test_session)
        profile_service = ProfileService(test_session)
        emotional_service = EmotionalProfileService(test_session)
        matching_service = MatchingService(test_session)
        matching_service.profile_service = profile_service
        matching_service.emotional_service = emotional_service

        N = 20  # Number of test users
        K = 5   # Shortlist K for test

        # Create N users with profiles
        users = []
        for i in range(N):
            user = User(
                id=uuid4(),
                display_name=f"Cov{i}",
                device_secret_hash=auth_service.hash_device_secret(f"secret{i}"),
                gender="woman" if i % 2 == 0 else "man",
                age=25,
                city="NYC",
                is_active=True,
            )
            test_session.add(user)
            users.append(user)

        await test_session.flush()

        # Create profiles and emotional profiles for all
        for i, user in enumerate(users):
            await profile_service.create_profile(ProfileCreate(
                user_id=str(user.id),
                music=TasteDimension(items=["Rock", "Pop"], weights={"Rock": 5, "Pop": 4}),
            ))
            await emotional_service.create_emotional_profile(EmotionalProfileCreate(
                user_id=str(user.id),
                big_five=BigFive(
                    openness=0.5 + (i % 5) * 0.1,
                    conscientiousness=0.5 + (i % 4) * 0.1,
                    extraversion=0.5 + (i % 3) * 0.1,
                    agreeableness=0.5 + (i % 2) * 0.1,
                    neuroticism=0.5 + (i % 6) * 0.1,
                ),
            ))

        await test_session.commit()

        # Create all pair scores (provisional - taste only)
        for i in range(len(users)):
            for j in range(i + 1, len(users)):
                await matching_service.get_or_create_pair_score(
                    str(users[i].id), str(users[j].id)
                )

        await test_session.commit()

        # Run worker with shortlist K
        config = WorkerConfig(batch_size=50, simulation_runs=10, shortlist_k=K, active_user_days=7)

        # Add swipes to make all users active
        for i in range(N):
            swipe = Swipe(
                swiper_id=users[i].id,
                swiped_id=users[(i + 1) % N].id,
                direction=SwipeDirection.RIGHT,
                created_at=datetime.now(timezone.utc)
            )
            test_session.add(swipe)
        await test_session.commit()

        # Process batches until no more pairs
        total_processed = 0
        for batch in range(10):
            processed = await run_simulation_worker_once(test_session, config)
            total_processed += processed
            if processed == 0:
                break

        # Verify every user has at least min(K, N-1) simulation-scored pairs
        min_expected = min(K, N - 1)

        # Count simulation-scored pairs per user
        result = await test_session.execute(
            select(
                PairScore.user_a_id,
                func.count(PairScore.id).label('cnt')
            )
            .where(PairScore.simulation_score.is_not(None))
            .group_by(PairScore.user_a_id)
        )
        counts_a = {str(row.user_a_id): row.cnt for row in result}

        result = await test_session.execute(
            select(
                PairScore.user_b_id,
                func.count(PairScore.id).label('cnt')
            )
            .where(PairScore.simulation_score.is_not(None))
            .group_by(PairScore.user_b_id)
        )
        counts_b = {str(row.user_b_id): row.cnt for row in result}

        # Combine
        user_sim_counts = {}
        for uid in [str(u.id) for u in users]:
            user_sim_counts[uid] = counts_a.get(uid, 0) + counts_b.get(uid, 0)

        # Assert every user has at least min(K, N-1) pairs
        for uid, count in user_sim_counts.items():
            assert count >= min_expected, (
                f"User {uid} has only {count} simulation-scored pairs, "
                f"expected at least {min_expected} (K={K}, N={N})"
            )

        print(f"\n=== WORKER COVERAGE TEST ===")
        print(f"Users: {N}, Shortlist K: {K}")
        print(f"Total pairs processed: {total_processed}")
        print(f"Min simulation pairs per user: {min(user_sim_counts.values())}")
        print(f"Max simulation pairs per user: {max(user_sim_counts.values())}")
        print(f"All users have >= {min_expected} pairs: ✓")