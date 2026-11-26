"""
Tests for the web database models.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from compatibility_engine.web.models import (
    CompatibilityCacheEntry,
    Database,
    Match,
    Profile,
    Swipe,
    User,
    create_database,
)


@pytest.fixture
def temp_db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    yield db_path
    Path(db_path).unlink(missing_ok=True)


@pytest.fixture
def db(temp_db):
    return create_database(temp_db)


class TestUserOperations:
    def test_create_and_get_user(self, db):
        user = db.create_user("user1", "Test User")
        assert user.user_id == "user1"
        assert user.display_name == "Test User"

        fetched = db.get_user("user1")
        assert fetched is not None
        assert fetched.user_id == "user1"
        assert fetched.display_name == "Test User"

    def test_get_nonexistent_user(self, db):
        assert db.get_user("nonexistent") is None

    def test_list_users(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        users = db.list_users()
        assert len(users) == 2
        assert users[0].user_id == "user1"
        assert users[1].user_id == "user2"

    def test_delete_user(self, db):
        db.create_user("user1", "User One")
        assert db.delete_user("user1") is True
        assert db.get_user("user1") is None
        assert db.delete_user("user1") is False


class TestProfileOperations:
    def test_upsert_and_get_profile(self, db):
        db.create_user("user1", "User One")
        profile_json = '{"user_id": "user1", "games": [{"name": "Hades"}]}'

        profile = db.upsert_profile("user1", profile_json)
        assert profile.user_id == "user1"
        assert profile.profile_json == profile_json

        fetched = db.get_profile("user1")
        assert fetched is not None
        assert fetched.profile_json == profile_json

    def test_upsert_updates_existing(self, db):
        db.create_user("user1", "User One")
        db.upsert_profile("user1", '{"games": [{"name": "Hades"}]}')
        db.upsert_profile("user1", '{"games": [{"name": "Elden Ring"}]}')

        fetched = db.get_profile("user1")
        assert "Elden Ring" in fetched.profile_json
        assert "Hades" not in fetched.profile_json


class TestSwipeOperations:
    def test_record_swipe(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        swipe = db.record_swipe("user1", "user2", "right")
        assert swipe.swiper_id == "user1"
        assert swipe.target_id == "user2"
        assert swipe.direction == "right"

    def test_record_swipe_updates_existing(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        db.record_swipe("user1", "user2", "left")
        swipe = db.record_swipe("user1", "user2", "right")
        assert swipe.direction == "right"

    def test_swipe_self_raises(self, db):
        db.create_user("user1", "User One")
        with pytest.raises(ValueError, match="cannot swipe on yourself"):
            db.record_swipe("user1", "user1", "right")

    def test_invalid_direction_raises(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        with pytest.raises(ValueError, match="direction must be"):
            db.record_swipe("user1", "user2", "up")

    def test_get_swipes_by_swiper(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        db.create_user("user3", "User Three")

        db.record_swipe("user1", "user2", "right")
        db.record_swipe("user1", "user3", "left")

        swipes = db.get_swipes_by_swiper("user1")
        assert len(swipes) == 2

    def test_get_swipe(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        db.record_swipe("user1", "user2", "right")
        swipe = db.get_swipe("user1", "user2")
        assert swipe is not None
        assert swipe.direction == "right"

        assert db.get_swipe("user2", "user1") is None

    def test_get_right_swipes(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        db.create_user("user3", "User Three")

        db.record_swipe("user1", "user2", "right")
        db.record_swipe("user1", "user3", "left")

        right_swipes = db.get_right_swipes("user1")
        assert right_swipes == {"user2"}

    def test_get_swiped_user_ids(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        db.create_user("user3", "User Three")

        db.record_swipe("user1", "user2", "right")
        db.record_swipe("user1", "user3", "left")

        swiped = db.get_swiped_user_ids("user1")
        assert swiped == {"user2", "user3"}


class TestMatchOperations:
    def test_create_match_mutual_right(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        db.record_swipe("user1", "user2", "right")
        db.record_swipe("user2", "user1", "right")

        match = db.create_match_if_mutual("user1", "user2")
        assert match is not None
        assert match.user_a_id == "user1"
        assert match.user_b_id == "user2"

    def test_no_match_if_not_mutual(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        db.record_swipe("user1", "user2", "right")
        # user2 didn't swipe

        match = db.create_match_if_mutual("user1", "user2")
        assert match is None

    def test_no_match_if_left_swipe(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        db.record_swipe("user1", "user2", "right")
        db.record_swipe("user2", "user1", "left")

        match = db.create_match_if_mutual("user1", "user2")
        assert match is None

    def test_match_idempotent(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        db.record_swipe("user1", "user2", "right")
        db.record_swipe("user2", "user1", "right")

        match1 = db.create_match_if_mutual("user1", "user2")
        match2 = db.create_match_if_mutual("user1", "user2")
        assert match1.id == match2.id

    def test_get_matches_for_user(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        db.create_user("user3", "User Three")

        # Create matches: user1-user2, user1-user3
        db.record_swipe("user1", "user2", "right")
        db.record_swipe("user2", "user1", "right")
        db.create_match_if_mutual("user1", "user2")

        db.record_swipe("user1", "user3", "right")
        db.record_swipe("user3", "user1", "right")
        db.create_match_if_mutual("user1", "user3")

        matches = db.get_matches_for_user("user1")
        assert len(matches) == 2


class TestCompatibilityCache:
    def test_cache_and_get(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        domain_scores = [{"domain": "game", "score": 100.0}]
        shared_items = ["Hades"]
        song_pairs = [{"song_a": {"name": "Song"}, "score": 90.0}]

        entry = db.cache_compatibility(
            "user1", "user2", 95.0, domain_scores, shared_items, song_pairs
        )
        assert entry.overall_score == 95.0
        assert entry.user_a_id == "user1"
        assert entry.user_b_id == "user2"

        # Retrieve (order shouldn't matter)
        fetched = db.get_cached_compatibility("user2", "user1")
        assert fetched is not None
        assert fetched.overall_score == 95.0
        assert fetched.domain_scores == domain_scores
        assert fetched.shared_items == shared_items
        assert fetched.song_pairs == song_pairs

    def test_cache_updates_existing(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")

        db.cache_compatibility("user1", "user2", 50.0, [], [], [])
        db.cache_compatibility("user1", "user2", 100.0, [], [], [])

        fetched = db.get_cached_compatibility("user1", "user2")
        assert fetched.overall_score == 100.0


class TestFeedCandidates:
    def test_feed_excludes_self_and_swiped(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        db.create_user("user3", "User Three")
        db.create_user("user4", "User Four")

        # Cache compatibilities
        db.cache_compatibility("user1", "user2", 90.0, [], [], [])
        db.cache_compatibility("user1", "user3", 80.0, [], [], [])
        db.cache_compatibility("user1", "user4", 70.0, [], [], [])

        # Swipe on user2
        db.record_swipe("user1", "user2", "left")

        candidates = db.get_feed_candidates("user1", limit=10)
        user_ids = [c[0] for c in candidates]

        assert "user1" not in user_ids  # Self excluded
        assert "user2" not in user_ids  # Swiped excluded
        assert "user3" in user_ids
        assert "user4" in user_ids

    def test_feed_ranked_by_score(self, db):
        db.create_user("user1", "User One")
        db.create_user("user2", "User Two")
        db.create_user("user3", "User Three")

        db.cache_compatibility("user1", "user2", 70.0, [], [], [])
        db.cache_compatibility("user1", "user3", 90.0, [], [], [])

        candidates = db.get_feed_candidates("user1", limit=10)
        assert candidates[0][0] == "user3"  # Higher score first
        assert candidates[1][0] == "user2"

    def test_feed_limit(self, db):
        db.create_user("user1", "User One")
        for i in range(2, 10):
            db.create_user(f"user{i}", f"User {i}")
            db.cache_compatibility("user1", f"user{i}", float(100 - i * 5), [], [], [])

        candidates = db.get_feed_candidates("user1", limit=3)
        assert len(candidates) == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])