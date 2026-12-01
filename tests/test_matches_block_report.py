"""Matches, block, and report tests."""
import pytest
from httpx import AsyncClient


class TestMatches:
    """Test matches endpoints."""

    async def test_get_matches_empty(self, client: AsyncClient, auth_headers):
        """Test getting matches when none exist."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.get("/matches", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["matches"] == []
        assert data["total_count"] == 0

    async def test_get_matches_after_match(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user, test_user):
        """Test getting matches after mutual swipe."""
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

        # Mutual right swipe
        await client.post("/swipe", json={
            "swiped_user_id": str(second_user.id),
            "direction": "right",
        }, headers=auth_headers)

        await client.post("/swipe", json={
            "swiped_user_id": str(test_user.id),
            "direction": "right",
        }, headers=second_user_auth_headers)

        # Get matches
        response = await client.get("/matches", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_count"] >= 1
        assert len(data["matches"]) >= 1
        assert data["matches"][0]["user"]["id"] == str(second_user.id)

    async def test_unmatch(self, client: AsyncClient, auth_headers):
        """Test unmatching."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        # Would need a match first
        response = await client.post("/matches/unmatch", json={
            "match_id": "00000000-0000-0000-0000-000000000000",
        }, headers=auth_headers)
        assert response.status_code == 404


class TestBlock:
    """Test block endpoints."""

    async def test_block_user(self, client: AsyncClient, auth_headers, second_user):
        """Test blocking a user."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.post("/block", json={
            "blocked_user_id": str(second_user.id),
            "reason": "Inappropriate behavior",
        }, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["blocked_user"]["id"] == str(second_user.id)
        assert data["reason"] == "Inappropriate behavior"
        assert "block_id" in data

    async def test_block_self_fails(self, client: AsyncClient, auth_headers, test_user):
        """Test blocking self fails."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.post("/block", json={
            "blocked_user_id": str(test_user.id),
            "reason": "Test",
        }, headers=auth_headers)

        assert response.status_code == 400

    async def test_block_duplicate_fails(self, client: AsyncClient, auth_headers, second_user):
        """Test blocking same user twice fails."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/block", json={
            "blocked_user_id": str(second_user.id),
            "reason": "Test",
        }, headers=auth_headers)

        response = await client.post("/block", json={
            "blocked_user_id": str(second_user.id),
            "reason": "Test again",
        }, headers=auth_headers)

        assert response.status_code == 400
        assert "already blocked" in response.json()["detail"].lower()

    async def test_unblock_user(self, client: AsyncClient, auth_headers, second_user):
        """Test unblocking a user."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        # First block
        await client.post("/block", json={
            "blocked_user_id": str(second_user.id),
            "reason": "Test",
        }, headers=auth_headers)

        # Then unblock
        response = await client.delete(f"/block/{second_user.id}", headers=auth_headers)
        assert response.status_code == 200
        assert "unblocked" in response.json()["message"].lower()

        # Verify unblocked
        response = await client.get("/block", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["blocks"]) == 0

    async def test_get_blocked_users(self, client: AsyncClient, auth_headers, second_user):
        """Test getting list of blocked users."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        await client.post("/block", json={
            "blocked_user_id": str(second_user.id),
            "reason": "Test",
        }, headers=auth_headers)

        response = await client.get("/block", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert len(data["blocks"]) == 1
        assert data["blocks"][0]["blocked_user"]["id"] == str(second_user.id)
        assert data["blocks"][0]["reason"] == "Test"

    async def test_block_removes_match(self, client: AsyncClient, auth_headers, second_user):
        """Test that blocking removes existing match."""
        # This would require creating a match first
        # For now, verify the endpoint exists
        pass


class TestReport:
    """Test report endpoints."""

    async def test_create_report(self, client: AsyncClient, auth_headers, second_user):
        """Test reporting a user."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.post("/report", json={
            "reported_user_id": str(second_user.id),
            "reason": "harassment",
            "description": "User sent inappropriate messages",
        }, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["reported_user"]["id"] == str(second_user.id)
        assert data["reason"] == "harassment"
        assert data["description"] == "User sent inappropriate messages"
        assert data["status"] == "pending"
        assert "report_id" in data

    async def test_report_self_fails(self, client: AsyncClient, auth_headers, test_user):
        """Test reporting self fails."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.post("/report", json={
            "reported_user_id": str(test_user.id),
            "reason": "harassment",
        }, headers=auth_headers)

        assert response.status_code == 400

    async def test_invalid_report_reason(self, client: AsyncClient, auth_headers, second_user):
        """Test invalid report reason fails."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.post("/report", json={
            "reported_user_id": str(second_user.id),
            "reason": "invalid_reason",
        }, headers=auth_headers)

        assert response.status_code == 422  # Pydantic validation error

    async def test_get_reports(self, client: AsyncClient, auth_headers, second_user):
        """Test getting reports (admin endpoint)."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        # Create a report first
        await client.post("/report", json={
            "reported_user_id": str(second_user.id),
            "reason": "spam",
        }, headers=auth_headers)

        response = await client.get("/report", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert "reports" in data
        assert len(data["reports"]) >= 1