"""
Tests for the Swipe Matcher web API endpoints.

Tests cover:
- User creation and listing
- Profile creation and retrieval
- Feed ranking (compatibility order, excluding swiped users)
- Swipe recording and mutual match logic
- Matches retrieval
- Compatibility report endpoint
- Precomputation
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from compatibility_engine import EngineConfig, ScoringConfig
from compatibility_engine.web.api import app
from compatibility_engine.web.models import create_database
from compatibility_engine.web.service import create_service


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    # Use a unique path for each test to avoid any sharing
    import uuid
    db_path = f"/tmp/test_swipe_{uuid.uuid4().hex}.db"
    yield db_path
    # Cleanup
    Path(db_path).unlink(missing_ok=True)


@pytest.fixture
def client(temp_db):
    """Create a test client with a fresh database."""
    # Override the dependency to use our test service
    import compatibility_engine.web.api as api_module

    db = create_database(temp_db)
    config = EngineConfig(scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0))
    service = create_service(temp_db, config)

    # Override the dependency
    app.dependency_overrides[api_module.get_service] = lambda: service
    app.dependency_overrides[api_module.get_db] = lambda: db

    with TestClient(app) as test_client:
        yield test_client

    # Clear overrides
    app.dependency_overrides.clear()


@pytest.fixture
def demo_users(client):
    """Create some demo users with profiles for testing."""
    # Create users
    users = [
        {"user_id": "user_a", "display_name": "Alice"},
        {"user_id": "user_b", "display_name": "Bob"},
        {"user_id": "user_c", "display_name": "Charlie"},
        {"user_id": "user_d", "display_name": "Diana"},
    ]
    for u in users:
        client.post("/api/users", json=u)

    # Create profiles with varying compatibility
    # Alice: likes Hades, Radiohead
    client.post("/api/profiles/user_a", json={
        "games": "Hades:10, Elden Ring:8",
        "artists": "Radiohead:10, Pink Floyd:9",
        "songs": "Paranoid Android | Radiohead:10, Time | Pink Floyd:9",
    })

    # Bob: likes Hades, Radiohead (high compatibility with Alice)
    client.post("/api/profiles/user_b", json={
        "games": "Hades:10, Celeste:7",
        "artists": "Radiohead:10, Tame Impala:8",
        "songs": "Paranoid Android | Radiohead:10, The Less I Know The Better | Tame Impala:8",
    })

    # Charlie: likes different games, different music (low compatibility)
    client.post("/api/profiles/user_c", json={
        "games": "FIFA 24:9, NBA 2K24:8",
        "artists": "Drake:9, Kendrick Lamar:8",
        "songs": "God's Plan | Drake:9, HUMBLE. | Kendrick Lamar:8",
    })

    # Diana: partial overlap with Alice
    client.post("/api/profiles/user_d", json={
        "games": "Hades:8, Stardew Valley:9",
        "artists": "Radiohead:7, Phoebe Bridgers:9",
        "songs": "Karma Police | Radiohead:7, Motion Sickness | Phoebe Bridgers:9",
    })

    return users


class TestUserEndpoints:
    def test_create_user(self, client):
        resp = client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["user_id"] == "test1"
        assert data["display_name"] == "Test User"

    def test_create_duplicate_user_fails(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        resp = client.post("/api/users", json={"user_id": "test1", "display_name": "Test User 2"})
        assert resp.status_code == 400

    def test_list_users(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        client.post("/api/users", json={"user_id": "test2", "display_name": "Test User 2"})
        resp = client.get("/api/users")
        assert resp.status_code == 200
        users = resp.json()
        assert len(users) == 2

    def test_get_user(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        resp = client.get("/api/users/test1")
        assert resp.status_code == 200
        assert resp.json()["display_name"] == "Test User"

    def test_get_nonexistent_user(self, client):
        resp = client.get("/api/users/nonexistent")
        assert resp.status_code == 404

    def test_delete_user(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        resp = client.delete("/api/users/test1")
        assert resp.status_code == 200
        resp = client.get("/api/users/test1")
        assert resp.status_code == 404


class TestProfileEndpoints:
    def test_create_profile(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        resp = client.post("/api/profiles/test1", json={
            "games": "Hades:10, Elden Ring:8",
            "artists": "Radiohead:10",
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "saved"

    def test_get_profile(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        client.post("/api/profiles/test1", json={"games": "Hades:10"})
        resp = client.get("/api/profiles/test1")
        assert resp.status_code == 200
        data = resp.json()
        assert "games" in data
        assert len(data["games"]) == 1
        assert data["games"][0]["name"] == "Hades"

    def test_get_nonexistent_profile(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        resp = client.get("/api/profiles/test1")
        assert resp.status_code == 404

    def test_update_profile(self, client):
        client.post("/api/users", json={"user_id": "test1", "display_name": "Test User"})
        client.post("/api/profiles/test1", json={"games": "Hades:10"})
        resp = client.post("/api/profiles/test1", json={"games": "Elden Ring:9"})
        assert resp.status_code == 200
        resp = client.get("/api/profiles/test1")
        data = resp.json()
        assert len(data["games"]) == 1
        assert data["games"][0]["name"] == "Elden Ring"


class TestFeedEndpoint:
    def test_feed_ranked_by_compatibility(self, client, demo_users):
        """Feed should be ranked by compatibility score (highest first)."""
        # Precompute compatibilities
        client.post("/api/precompute")

        resp = client.get("/api/feed/user_a?limit=10")
        assert resp.status_code == 200
        feed = resp.json()

        # Should have candidates (user_b, user_c, user_d)
        assert len(feed) == 3

        # user_b should be first (highest compatibility - shares Hades + Radiohead)
        assert feed[0]["user_id"] == "user_b"
        assert feed[0]["compatibility_score"] > feed[1]["compatibility_score"]

        # user_d should be second (partial overlap)
        assert feed[1]["user_id"] == "user_d"

        # user_c should be last (low compatibility)
        assert feed[2]["user_id"] == "user_c"

    def test_feed_excludes_self(self, client, demo_users):
        """Feed should not include the user themselves."""
        client.post("/api/precompute")
        resp = client.get("/api/feed/user_a?limit=10")
        feed = resp.json()
        user_ids = [c["user_id"] for c in feed]
        assert "user_a" not in user_ids

    def test_feed_excludes_already_swiped(self, client, demo_users):
        """Feed should exclude users already swiped on."""
        client.post("/api/precompute")

        # Swipe on user_b
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "left"})

        resp = client.get("/api/feed/user_a?limit=10")
        feed = resp.json()
        user_ids = [c["user_id"] for c in feed]

        assert "user_b" not in user_ids
        assert len(feed) == 2  # Only user_c and user_d remain

    def test_feed_excludes_both_directions(self, client, demo_users):
        """Feed should exclude users swiped in either direction."""
        client.post("/api/precompute")

        # Swipe right on user_b, left on user_c
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "right"})
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_c", "direction": "left"})

        resp = client.get("/api/feed/user_a?limit=10")
        feed = resp.json()
        user_ids = [c["user_id"] for c in feed]

        assert "user_b" not in user_ids
        assert "user_c" not in user_ids
        assert len(feed) == 1  # Only user_d remains
        assert feed[0]["user_id"] == "user_d"

    def test_feed_requires_profile(self, client):
        """Feed should return empty for user without profile."""
        client.post("/api/users", json={"user_id": "empty_user", "display_name": "Empty"})
        resp = client.get("/api/feed/empty_user")
        assert resp.status_code == 200
        assert resp.json() == []


class TestSwipeEndpoint:
    def test_swipe_left(self, client, demo_users):
        resp = client.post("/api/swipe", json={
            "swiper_id": "user_a", "target_id": "user_b", "direction": "left"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["swipe"]["direction"] == "left"
        assert data["match"] is None

    def test_swipe_right_no_match(self, client, demo_users):
        resp = client.post("/api/swipe", json={
            "swiper_id": "user_a", "target_id": "user_b", "direction": "right"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["swipe"]["direction"] == "right"
        assert data["match"] is None  # No mutual match yet

    def test_mutual_match_created(self, client, demo_users):
        """Match should be created when both users swipe right."""
        # user_a swipes right on user_b
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "right"})

        # user_b swipes right on user_a -> match created
        resp = client.post("/api/swipe", json={"swiper_id": "user_b", "target_id": "user_a", "direction": "right"})

        assert resp.status_code == 200
        data = resp.json()
        assert data["match"] is not None
        assert data["match"]["user_a_id"] == "user_a"
        assert data["match"]["user_b_id"] == "user_b"

    def test_match_not_created_on_left(self, client, demo_users):
        """Match should not be created if either user swipes left."""
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "right"})
        resp = client.post("/api/swipe", json={"swiper_id": "user_b", "target_id": "user_a", "direction": "left"})
        assert resp.status_code == 200
        assert resp.json()["match"] is None

    def test_swipe_self_fails(self, client, demo_users):
        """Cannot swipe on yourself."""
        resp = client.post("/api/swipe", json={
            "swiper_id": "user_a", "target_id": "user_a", "direction": "right"
        })
        assert resp.status_code == 400

    def test_swipe_nonexistent_user_fails(self, client, demo_users):
        resp = client.post("/api/swipe", json={
            "swiper_id": "user_a", "target_id": "nonexistent", "direction": "right"
        })
        assert resp.status_code == 404

    def test_swipe_updates_existing(self, client, demo_users):
        """Swiping again on same user should update direction."""
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "left"})
        resp = client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "right"})
        assert resp.status_code == 200
        assert resp.json()["swipe"]["direction"] == "right"


class TestMatchesEndpoint:
    def test_get_matches_empty(self, client, demo_users):
        resp = client.get("/api/matches/user_a")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_get_matches_after_mutual_swipe(self, client, demo_users):
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "right"})
        client.post("/api/swipe", json={"swiper_id": "user_b", "target_id": "user_a", "direction": "right"})

        resp = client.get("/api/matches/user_a")
        assert resp.status_code == 200
        matches = resp.json()
        assert len(matches) == 1
        assert matches[0]["other_user"]["user_id"] == "user_b"
        assert matches[0]["compatibility_score"] > 0

    def test_matches_symmetric(self, client, demo_users):
        """Matches should appear for both users."""
        client.post("/api/swipe", json={"swiper_id": "user_a", "target_id": "user_b", "direction": "right"})
        client.post("/api/swipe", json={"swiper_id": "user_b", "target_id": "user_a", "direction": "right"})

        resp_a = client.get("/api/matches/user_a")
        resp_b = client.get("/api/matches/user_b")

        assert len(resp_a.json()) == 1
        assert len(resp_b.json()) == 1
        assert resp_a.json()[0]["other_user"]["user_id"] == "user_b"
        assert resp_b.json()[0]["other_user"]["user_id"] == "user_a"


class TestCompatibilityEndpoint:
    def test_get_compatibility_report(self, client, demo_users):
        resp = client.get("/api/compatibility/user_a/user_b")
        assert resp.status_code == 200
        report = resp.json()

        assert report["user_a"]["user_id"] == "user_a"
        assert report["user_b"]["user_id"] == "user_b"
        assert "overall_score" in report
        assert "domain_scores" in report
        assert "top_song_pairs" in report
        assert "shared_items" in report

    def test_compatibility_symmetric(self, client, demo_users):
        """Compatibility should be symmetric."""
        resp_ab = client.get("/api/compatibility/user_a/user_b")
        resp_ba = client.get("/api/compatibility/user_b/user_a")

        assert resp_ab.status_code == 200
        assert resp_ba.status_code == 200
        assert resp_ab.json()["overall_score"] == resp_ba.json()["overall_score"]

    def test_compatibility_nonexistent_user(self, client, demo_users):
        resp = client.get("/api/compatibility/user_a/nonexistent")
        assert resp.status_code == 404


class TestPrecomputeEndpoint:
    def test_precompute(self, client, demo_users):
        resp = client.post("/api/precompute")
        assert resp.status_code == 200
        data = resp.json()
        assert "computed_pairs" in data
        # 4 users = 6 pairs, but only 4 have profiles = 6 pairs
        assert data["computed_pairs"] == 6

    def test_precompute_idempotent(self, client, demo_users):
        """Running precompute twice should not double-count."""
        client.post("/api/precompute")
        resp = client.post("/api/precompute")
        assert resp.json()["computed_pairs"] == 0


class TestSeedEndpoint:
    def test_seed_creates_users(self, client):
        resp = client.post("/api/seed", json={"count": 5})
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 5
        assert len(data["created"]) == 5

        # Verify users exist
        resp = client.get("/api/users")
        users = resp.json()
        assert len(users) >= 5

    def test_seed_profiles_exist(self, client):
        client.post("/api/seed", json={"count": 3})
        users_resp = client.get("/api/users")
        users = users_resp.json()

        for user in users[:3]:
            prof_resp = client.get(f"/api/profiles/{user['user_id']}")
            assert prof_resp.status_code == 200
            assert "games" in prof_resp.json() or "artists" in prof_resp.json()


class TestIntegration:
    def test_full_flow(self, client):
        """Test complete flow: create users, profiles, swipe, match, view."""
        # Create users
        client.post("/api/users", json={"user_id": "u1", "display_name": "User One"})
        client.post("/api/users", json={"user_id": "u2", "display_name": "User Two"})

        # Create similar profiles
        client.post("/api/profiles/u1", json={"games": "Hades:10", "artists": "Radiohead:10"})
        client.post("/api/profiles/u2", json={"games": "Hades:10", "artists": "Radiohead:10"})

        # Precompute
        client.post("/api/precompute")

        # Check feed
        feed = client.get("/api/feed/u1").json()
        assert len(feed) == 1
        assert feed[0]["user_id"] == "u2"

        # Swipe right both ways
        client.post("/api/swipe", json={"swiper_id": "u1", "target_id": "u2", "direction": "right"})
        client.post("/api/swipe", json={"swiper_id": "u2", "target_id": "u1", "direction": "right"})

        # Check matches
        matches = client.get("/api/matches/u1").json()
        assert len(matches) == 1
        assert matches[0]["other_user"]["user_id"] == "u2"

        # Check compatibility report
        report = client.get("/api/compatibility/u1/u2").json()
        assert report["overall_score"] == 100.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])