"""Profile (taste) tests."""
import pytest
from httpx import AsyncClient


class TestProfile:
    """Test profile endpoints."""

    async def test_get_profile_not_found(self, client: AsyncClient, auth_headers):
        """Test getting profile when not created yet."""
        response = await client.get("/profile", headers=auth_headers)
        assert response.status_code == 404

    async def test_create_profile(self, client: AsyncClient, auth_headers):
        """Test creating a taste profile."""
        profile_data = {
            "user_id": "",  # Will be filled from auth
            "music": {"items": ["Indie Rock", "Jazz"], "weights": {"Indie Rock": 5, "Jazz": 4}},
            "movies": {"items": ["Sci-Fi", "Drama"], "weights": {"Sci-Fi": 5, "Drama": 3}},
            "books": {"items": ["Science Fiction"], "weights": {"Science Fiction": 5}},
        }

        response = await client.post("/profile", json=profile_data, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] != ""
        assert "music" in data
        assert data["music"]["items"] == ["Indie Rock", "Jazz"]

    async def test_create_profile_wrong_user(self, client: AsyncClient, auth_headers, second_user):
        """Test creating profile for another user fails."""
        profile_data = {
            "user_id": str(second_user.id),
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }

        response = await client.post("/profile", json=profile_data, headers=auth_headers)
        assert response.status_code == 403

    async def test_update_profile(self, client: AsyncClient, auth_headers):
        """Test updating a taste profile."""
        # First create a profile and complete onboarding
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        # Update it
        response = await client.patch("/profile", json={
            "music": {"items": ["Rock", "Jazz"], "weights": {"Rock": 4, "Jazz": 5}},
            "movies": {"items": ["Comedy"], "weights": {"Comedy": 5}},
        }, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert "Jazz" in data["music"]["items"]
        assert "movies" in data

    async def test_delete_profile(self, client: AsyncClient, auth_headers):
        """Test deleting a taste profile."""
        # First create a profile and complete onboarding
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        # Delete it
        response = await client.delete("/profile", headers=auth_headers)
        assert response.status_code == 204

        # Verify it's gone
        response = await client.get("/profile", headers=auth_headers)
        assert response.status_code == 404

    async def test_get_matched_user_profile(self, client: AsyncClient, auth_headers, second_user_auth_headers, second_user):
        """Test getting a matched user's profile with score."""
        # Create profiles for both users
        await client.post("/profile", json={
            "user_id": "",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)

        # Create profile for second user
        await client.post("/profile", json={
            "user_id": "",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=second_user_auth_headers)

        # Test the endpoint directly - should fail because not matched
        response = await client.get(f"/profile/{second_user.id}", headers=auth_headers)
        assert response.status_code == 403


class TestEmotionalProfile:
    """Test emotional profile endpoints (private data)."""

    async def test_create_emotional_profile(self, client: AsyncClient, auth_headers):
        """Test creating an emotional profile."""
        emotional_data = {
            "user_id": "",
            "big_five": {
                "openness": 0.8,
                "conscientiousness": 0.7,
                "extraversion": 0.6,
                "agreeableness": 0.75,
                "neuroticism": 0.3,
            },
            "attachment": {
                "secure": 0.6,
                "anxious": 0.2,
                "avoidant": 0.15,
                "disorganized": 0.05,
            },
            "conflict_style": {
                "pursue": 0.3,
                "withdraw": 0.2,
                "escalate": 0.1,
                "need_space_first": 0.3,
                "check_in_gently": 0.4,
            },
            "social_energy": {
                "recharges_alone": 0.7,
                "recharges_with_others": 0.3,
                "group_comfort": 0.4,
                "one_on_one_preference": 0.8,
            },
            "easy_situations": ["Cooking together", "Hiking"],
            "hard_situations": [
                {"situation": "Partner stressed", "trait_rating": 4, "what_helps": "Listen without fixing"}
            ],
        }

        response = await client.post("/emotional", json=emotional_data, headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["big_five"]["openness"] == 0.8
        assert len(data["easy_situations"]) == 2

    async def test_get_emotional_profile(self, client: AsyncClient, auth_headers):
        """Test getting own emotional profile."""
        # First create one
        await client.post("/emotional", json={
            "user_id": "",
            "big_five": {"openness": 0.5, "conscientiousness": 0.5, "extraversion": 0.5, "agreeableness": 0.5, "neuroticism": 0.5},
        }, headers=auth_headers)

        response = await client.get("/emotional", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["big_five"]["openness"] == 0.5

    async def test_update_emotional_profile(self, client: AsyncClient, auth_headers):
        """Test updating emotional profile."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={
            "user_id": "",
            "big_five": {"openness": 0.5, "conscientiousness": 0.5, "extraversion": 0.5, "agreeableness": 0.5, "neuroticism": 0.5},
        }, headers=auth_headers)

        response = await client.patch("/emotional", json={
            "big_five": {"openness": 0.9, "conscientiousness": 0.5, "extraversion": 0.5, "agreeableness": 0.5, "neuroticism": 0.5},
        }, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["big_five"]["openness"] == 0.9

    async def test_delete_emotional_profile(self, client: AsyncClient, auth_headers):
        """Test deleting emotional profile."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={
            "user_id": "",
            "big_five": {"openness": 0.5, "conscientiousness": 0.5, "extraversion": 0.5, "agreeableness": 0.5, "neuroticism": 0.5},
        }, headers=auth_headers)

        response = await client.delete("/emotional", headers=auth_headers)
        assert response.status_code == 204

        response = await client.get("/emotional", headers=auth_headers)
        assert response.status_code == 200
        assert response.json() is None


class TestPreferences:
    """Test preferences endpoints."""

    async def test_get_preferences(self, client: AsyncClient, auth_headers):
        """Test getting preferences (created by default on signup)."""
        response = await client.get("/preferences", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["min_age"] == 18
        assert data["max_age"] == 99
        assert data["genders_of_interest"] == ["everyone"]

    async def test_update_preferences(self, client: AsyncClient, auth_headers):
        """Test updating preferences."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.patch("/preferences", json={
            "min_age": 25,
            "max_age": 40,
            "genders_of_interest": ["woman", "nonbinary"],
            "cities_of_interest": ["New York", "Brooklyn"],
        }, headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["min_age"] == 25
        assert data["max_age"] == 40
        assert data["genders_of_interest"] == ["woman", "nonbinary"]
        assert "New York" in data["cities_of_interest"]

    async def test_invalid_age_range(self, client: AsyncClient, auth_headers):
        """Test invalid age range fails."""
        # Complete onboarding first
        await client.post("/profile", json={
            "user_id": "",
            "first_name": "TestUser",
            "music": {"items": ["Rock"], "weights": {"Rock": 5}},
        }, headers=auth_headers)
        await client.post("/emotional", json={"user_id": ""}, headers=auth_headers)

        response = await client.patch("/preferences", json={
            "min_age": 40,
            "max_age": 25,
        }, headers=auth_headers)

        assert response.status_code == 400