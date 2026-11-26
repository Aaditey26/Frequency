"""
Tests for the SwipeService business logic.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from compatibility_engine import EngineConfig, ScoringConfig
from compatibility_engine.web.service import create_service


@pytest.fixture
def temp_db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    yield db_path
    Path(db_path).unlink(missing_ok=True)


@pytest.fixture
def service(temp_db):
    config = EngineConfig(scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0))
    return create_service(temp_db, config)


class TestUserManagement:
    def test_create_and_list_users(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")
        users = service.list_users()
        assert len(users) == 2
        assert users[0]["user_id"] == "user1"

    def test_get_user(self, service):
        service.create_user("user1", "User One")
        user = service.get_user("user1")
        assert user is not None
        assert user["display_name"] == "User One"

    def test_delete_user(self, service):
        service.create_user("user1", "User One")
        assert service.delete_user("user1") is True
        assert service.get_user("user1") is None


class TestProfileManagement:
    def test_upsert_profile(self, service):
        service.create_user("user1", "User One")
        result = service.upsert_profile("user1", {"games": "Hades:10"})
        assert result["status"] == "saved"

        profile = service.get_profile("user1")
        assert profile is not None
        assert len(profile["games"]) == 1
        assert profile["games"][0]["name"] == "Hades"

    def test_profile_affinity_mapping(self, service):
        service.create_user("user1", "User One")
        service.upsert_profile("user1", {"games": "Hades:10, Elden Ring:7, Celeste:4"})

        profile = service.get_profile("user1")
        affinities = {g["name"]: g["affinity"] for g in profile["games"]}
        assert affinities["Hades"] == "obsessed"
        assert affinities["Elden Ring"] == "enthusiast"
        assert affinities["Celeste"] == "casual"

    def test_song_parsing(self, service):
        service.create_user("user1", "User One")
        service.upsert_profile("user1", {"songs": "Paranoid Android | Radiohead:10"})

        profile = service.get_profile("user1")
        song = profile["songs"][0]
        assert song["name"] == "Paranoid Android"
        assert song["artists"] == ["Radiohead"]

    def test_album_parsing(self, service):
        service.create_user("user1", "User One")
        service.upsert_profile("user1", {"albums": "OK Computer | Radiohead:10"})

        profile = service.get_profile("user1")
        album = profile["albums"][0]
        assert album["name"] == "OK Computer"


class TestCompatibilityComputation:
    def test_compute_compatibility_identical_profiles(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")

        service.upsert_profile("user1", {"games": "Hades:10", "artists": "Radiohead:10"})
        service.upsert_profile("user2", {"games": "Hades:10", "artists": "Radiohead:10"})

        report = service.compute_compatibility("user1", "user2")
        assert report is not None
        assert report.overall_score == 100.0

    def test_compute_compatibility_cached(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")

        service.upsert_profile("user1", {"games": "Hades:10"})
        service.upsert_profile("user2", {"games": "Hades:10"})

        # First call computes
        report1 = service.compute_compatibility("user1", "user2")
        # Second call uses cache
        report2 = service.compute_compatibility("user1", "user2")

        assert report1.overall_score == report2.overall_score

    def test_compute_compatibility_nonexistent_profile(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")
        # No profiles created

        report = service.compute_compatibility("user1", "user2")
        assert report is None


class TestFeedRanking:
    def test_feed_ranked_by_compatibility(self, service):
        service.create_user("user_a", "Alice")
        service.create_user("user_b", "Bob")
        service.create_user("user_c", "Charlie")

        # Alice and Bob share Hades + Radiohead (high compat)
        service.upsert_profile("user_a", {"games": "Hades:10", "artists": "Radiohead:10"})
        service.upsert_profile("user_b", {"games": "Hades:10", "artists": "Radiohead:10"})
        # Charlie has different tastes
        service.upsert_profile("user_c", {"games": "FIFA:9", "artists": "Drake:9"})

        # Precompute compatibilities to populate cache
        service.precompute_all_compatibilities()

        feed = service.get_feed("user_a", limit=10)
        assert len(feed) == 2
        assert feed[0]["user_id"] == "user_b"  # Higher compatibility
        assert feed[1]["user_id"] == "user_c"
        assert feed[0]["compatibility_score"] > feed[1]["compatibility_score"]

    def test_feed_excludes_self(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")
        service.upsert_profile("user1", {"games": "Hades:10"})
        service.upsert_profile("user2", {"games": "Hades:10"})

        feed = service.get_feed("user1")
        user_ids = [c["user_id"] for c in feed]
        assert "user1" not in user_ids

    def test_feed_excludes_swiped(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")
        service.create_user("user3", "User Three")
        service.upsert_profile("user1", {"games": "Hades:10"})
        service.upsert_profile("user2", {"games": "Hades:10"})
        service.upsert_profile("user3", {"games": "Hades:10"})

        # Swipe on user2
        service.swipe("user1", "user2", "left")

        feed = service.get_feed("user1")
        user_ids = [c["user_id"] for c in feed]
        assert "user2" not in user_ids
        assert "user3" in user_ids


class TestSwipeAndMatch:
    def test_swipe_left(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")

        result = service.swipe("user1", "user2", "left")
        assert result["swipe"]["direction"] == "left"
        assert result["match"] is None

    def test_swipe_right_creates_match_when_mutual(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")

        service.swipe("user1", "user2", "right")
        result = service.swipe("user2", "user1", "right")

        assert result["match"] is not None
        assert result["match"]["user_a_id"] == "user1"
        assert result["match"]["user_b_id"] == "user2"

    def test_swipe_right_no_match_if_not_mutual(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")

        result = service.swipe("user1", "user2", "right")
        assert result["match"] is None

    def test_get_matches(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")
        service.create_user("user3", "User Three")

        service.upsert_profile("user1", {"games": "Hades:10"})
        service.upsert_profile("user2", {"games": "Hades:10"})
        service.upsert_profile("user3", {"games": "Hades:10"})

        service.swipe("user1", "user2", "right")
        service.swipe("user2", "user1", "right")
        service.swipe("user1", "user3", "right")
        service.swipe("user3", "user1", "right")

        matches = service.get_matches("user1")
        assert len(matches) == 2
        other_ids = {m["other_user"]["user_id"] for m in matches}
        assert other_ids == {"user2", "user3"}

    def test_swipe_self_raises(self, service):
        service.create_user("user1", "User One")
        with pytest.raises(ValueError, match="Cannot swipe on yourself"):
            service.swipe("user1", "user1", "right")


class TestCompatibilityReport:
    def test_get_compatibility_report(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")
        service.upsert_profile("user1", {"games": "Hades:10", "artists": "Radiohead:10"})
        service.upsert_profile("user2", {"games": "Hades:10", "artists": "Radiohead:10"})

        report = service.get_compatibility_report("user1", "user2")
        assert report is not None
        assert report["overall_score"] == 100.0
        assert len(report["domain_scores"]) == 2
        assert "top_song_pairs" in report
        assert "shared_items" in report

    def test_compatibility_report_symmetric(self, service):
        service.create_user("user1", "User One")
        service.create_user("user2", "User Two")
        service.upsert_profile("user1", {"games": "Hades:10"})
        service.upsert_profile("user2", {"games": "Hades:10"})

        report_ab = service.get_compatibility_report("user1", "user2")
        report_ba = service.get_compatibility_report("user2", "user1")

        assert report_ab["overall_score"] == report_ba["overall_score"]


class TestPrecomputation:
    def test_precompute_all_compatibilities(self, service):
        for i in range(4):
            service.create_user(f"user{i}", f"User {i}")
            service.upsert_profile(f"user{i}", {"games": f"Game{i}:10"})

        count = service.precompute_all_compatibilities()
        # 4 users = 6 pairs
        assert count == 6

    def test_precompute_idempotent(self, service):
        for i in range(3):
            service.create_user(f"user{i}", f"User {i}")
            service.upsert_profile(f"user{i}", {"games": f"Game{i}:10"})

        service.precompute_all_compatibilities()
        count = service.precompute_all_compatibilities()
        assert count == 0  # Already cached


if __name__ == "__main__":
    pytest.main([__file__, "-v"])