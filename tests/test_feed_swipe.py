"""Feed and swipe tests."""
import pytest
from httpx import AsyncClient


class TestFeed:
    """Test feed endpoints."""

    async def test_feed_requires_profile(self, client: AsyncClient, auth_headers):
        """Test feed requires taste profile."""
        response = await client.get("/feed", headers=auth_headers)
        assert response.status_code == 403
        assert "onboarding" in response.json()["detail"].lower()

    async def test_feed_with_profile(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user):
        """Test feed returns candidates after profile creation."""
        # Create profile for current user
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
            "movies": {"items": ["Sci-Fi"], "weights": {"Sci-Fi": 5}},
        }, headers=auth_headers)

        # Create profile for second user
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser2",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
            "movies": {"items": ["Sci-Fi"], "weights": {"Sci-Fi": 5}},
        }, headers=second_user_auth_headers)

        # Create emotional profiles for onboarding_complete
        await client.post("/emotional", json={
            "user_id": "",
        }, headers=auth_headers)
        await client.post("/emotional", json={
            "user_id": "",
        }, headers=second_user_auth_headers)

        # Get feed
        response = await client.get("/feed", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total_count" in data
        assert data["total_count"] >= 1

        # Check feed item structure
        if data["items"]:
            item = data["items"][0]
            assert "user" in item
            assert "profile" in item
            assert "taste_score" in item
            assert "match_reasons" in item

    async def test_feed_pagination(self, client: AsyncClient, auth_headers):
        """Test feed pagination with cursor."""
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.get("/feed?limit=5", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "next_cursor" in data
        assert "has_more" in data

    async def test_profile_preview(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user):
        """Test getting a single profile preview."""
        # Create profiles
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser2",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=second_user_auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=second_user_auth_headers)

        # Get preview
        response = await client.get(f"/feed/{second_user.id}/preview", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["user"]["id"] == str(second_user.id)
        assert "taste_score" in data
        assert "match_reasons" in data


class TestSwipe:
    """Test swipe endpoints."""

    async def test_swipe_right_creates_match(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user, test_user):
        """Test right swipe creates match when mutual."""
        # Create profiles for both
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser2",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=second_user_auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=second_user_auth_headers)

        # First user swipes right
        response = await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "right",
        }, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["direction"] == "right"
        assert data["is_match"] == False  # Not mutual yet
        assert data["match_id"] is None

        # Second user swipes right (mutual)
        response = await client.post("/swipe", json={
            "swiped_user_id": str(test_user.id),
            "direction": "right",
        }, headers=second_user_auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["direction"] == "right"
        assert data["is_match"] == True
        assert data["match_id"] is not None

    async def test_swipe_left_no_match(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user):
        """Test left swipe doesn't create match."""
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser2",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=second_user_auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=second_user_auth_headers)

        response = await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "left",
        }, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["direction"] == "left"
        assert data["is_match"] == False

    async def test_swipe_self_fails(self, client: AsyncClient, auth_headers, test_user):
        """Test swiping on self fails."""
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.post("/swipe", json={
            "swiped_user_id": str(test_user.id),
            "direction": "right",
        }, headers=auth_headers)

        assert response.status_code == 400

    async def test_swipe_blocked_user_fails(self, client: AsyncClient, auth_headers, second_user):
        """Test swiping on blocked user fails."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        # Block second user
        await client.post("/block", json={
            "blocked_user_id": str(second_user.id),
            "reason": "Testing",
        }, headers=auth_headers)

        # Try to swipe
        response = await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "right",
        }, headers=auth_headers)

        assert response.status_code == 400
        assert "blocked" in response.json()["detail"].lower()

    async def test_swipe_already_matched_fails(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user, test_user):
        """Test swiping on already matched user fails."""
        # Create profiles
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser2",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=second_user_auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=second_user_auth_headers)

        # First swipes right
        await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "right",
        }, headers=auth_headers)

        # Second swipes right (match)
        await client.post("/swipe", json={
            "swiped_user_id": str(test_user.id),
            "direction": "right",
        }, headers=second_user_auth_headers)

        # First tries to swipe again
        response = await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "right",
        }, headers=auth_headers)

        assert response.status_code == 400
        assert "already matched" in response.json()["detail"].lower()

    async def test_swipe_idempotent(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user):
        """Test swiping same user twice updates direction."""
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser2",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=second_user_auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=second_user_auth_headers)

        # Swipe left
        await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "left",
        }, headers=auth_headers)

        # Swipe right (should update)
        response = await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "right",
        }, headers=auth_headers)

        assert response.status_code == 200
        assert response.json()["direction"] == "right"

    async def test_swipe_history(self, client: AsyncClient, auth_headers, second_user):
        """Test getting swipe history."""
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "right",
        }, headers=auth_headers)

        response = await client.get("/swipe/history", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "swipes" in data
        assert len(data["swipes"]) >= 1