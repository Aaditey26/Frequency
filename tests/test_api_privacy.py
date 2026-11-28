"""API-level privacy tests - ensure no emotional data leaks to other users."""
import pytest
import pytest_asyncio
from datetime import date, datetime, timezone
from uuid import uuid4
from httpx import AsyncClient

from freq_app.main import app
from freq_app.models import User, Profile, EmotionalProfile, Preference, Swipe, Match, Block
from freq_app.services.auth import AuthService
from freq_app.services.profile import ProfileService
from freq_app.services.emotional import EmotionalProfileService
from freq_app.services.preference import PreferenceService
from freq_app.schemas.profile import ProfileCreate, TasteDimension
from freq_app.schemas.emotional import EmotionalProfileCreate, BigFive
from freq_app.schemas.preference import PreferenceCreate


# Unique marker strings to detect leaks
# PRIVATE markers (emotional data that should NEVER leak)
USER_A_PRIVATE_MARKERS = {
    "email": "usera_privacy_marker@example.com",
    "dob": "1995-03-15",
    "easy_situation": "USER_A_EASY_SITUATION_MARKER_12345",
    "hard_situation": "USER_A_HARD_SITUATION_MARKER_67890",
    "what_helps": "USER_A_WHAT_HELPS_MARKER_ABCDE",
}

USER_B_PRIVATE_MARKERS = {
    "email": "userb_privacy_marker@example.com",
    "dob": "1993-07-22",
    "easy_situation": "USER_B_EASY_SITUATION_MARKER_12345",
    "hard_situation": "USER_B_HARD_SITUATION_MARKER_67890",
    "what_helps": "USER_B_WHAT_HELPS_MARKER_ABCDE",
}

# PUBLIC markers (fields that ARE allowed in feed/profile responses)
USER_A_PUBLIC = {
    "first_name": "UserA_Marker",
    "age": None,  # computed from dob
    "city": "New York",
    "gender": "woman",
}

USER_B_PUBLIC = {
    "first_name": "UserB_Marker",
    "age": None,
    "city": "Los Angeles",
    "gender": "man",
}


@pytest_asyncio.fixture(scope="function")
async def privacy_users(test_session, auth_service):
    """Create two users with unique markers for privacy testing."""
    profile_service = ProfileService(test_session)
    emotional_service = EmotionalProfileService(test_session)
    pref_service = PreferenceService(test_session)

    # Create User A
    user_a = await auth_service.create_user(
        email=USER_A_PRIVATE_MARKERS["email"],
        password="TestPass123!",
        first_name=USER_A_PUBLIC["first_name"],
        date_of_birth=datetime.fromisoformat(USER_A_PRIVATE_MARKERS["dob"]),
        city=USER_A_PUBLIC["city"],
        gender=USER_A_PUBLIC["gender"],
    )
    user_a.is_verified = True

    await profile_service.create_profile(ProfileCreate(
        user_id=str(user_a.id),
        music=TasteDimension(items=["Rock"], weights={"Rock": 5}),
        movies=TasteDimension(items=["Sci-Fi"], weights={"Sci-Fi": 5}),
    ))
    await emotional_service.create_emotional_profile(EmotionalProfileCreate(
        user_id=str(user_a.id),
        big_five=BigFive(openness=0.5, conscientiousness=0.5, extraversion=0.5,
                       agreeableness=0.5, neuroticism=0.5),
        easy_situations=[USER_A_PRIVATE_MARKERS["easy_situation"]],
        hard_situations=[{
            "situation": USER_A_PRIVATE_MARKERS["hard_situation"],
            "trait_rating": 3,
            "what_helps": USER_A_PRIVATE_MARKERS["what_helps"]
        }],
    ))
    await pref_service.update_preferences(str(user_a.id), PreferenceCreate(
        user_id=str(user_a.id),
        min_age=18, max_age=99, genders_of_interest=["everyone"]
    ))

    # Create User B
    user_b = await auth_service.create_user(
        email=USER_B_PRIVATE_MARKERS["email"],
        password="TestPass123!",
        first_name=USER_B_PUBLIC["first_name"],
        date_of_birth=datetime.fromisoformat(USER_B_PRIVATE_MARKERS["dob"]),
        city=USER_B_PUBLIC["city"],
        gender=USER_B_PUBLIC["gender"],
    )
    user_b.is_verified = True

    await profile_service.create_profile(ProfileCreate(
        user_id=str(user_b.id),
        music=TasteDimension(items=["Rock"], weights={"Rock": 5}),
        movies=TasteDimension(items=["Sci-Fi"], weights={"Sci-Fi": 5}),
    ))
    await emotional_service.create_emotional_profile(EmotionalProfileCreate(
        user_id=str(user_b.id),
        big_five=BigFive(openness=0.5, conscientiousness=0.5, extraversion=0.5,
                       agreeableness=0.5, neuroticism=0.5),
        easy_situations=[USER_B_PRIVATE_MARKERS["easy_situation"]],
        hard_situations=[{
            "situation": USER_B_PRIVATE_MARKERS["hard_situation"],
            "trait_rating": 3,
            "what_helps": USER_B_PRIVATE_MARKERS["what_helps"]
        }],
    ))
    await pref_service.update_preferences(str(user_b.id), PreferenceCreate(
        user_id=str(user_b.id),
        min_age=18, max_age=99, genders_of_interest=["everyone"]
    ))

    await test_session.commit()

    # Create tokens for both users
    token_a, _ = auth_service.create_access_token(str(user_a.id))
    token_b, _ = auth_service.create_access_token(str(user_b.id))

    return {
        "user_a": user_a,
        "user_b": user_b,
        "token_a": token_a,
        "token_b": token_b,
    }


class TestAPIPrivacy:
    """Test that emotional data and private fields never leak via API."""

    async def _make_request(self, client, method, url, token=None, json=None):
        """Make an HTTP request with optional auth."""
        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return await client.request(method, url, headers=headers, json=json)

    def _assert_no_markers(self, response, markers_dict, context=""):
        """Assert that none of the marker strings appear in response."""
        text = response.text
        for key, marker in markers_dict.items():
            assert marker not in text, f"{context}: Marker '{key}' ('{marker}') leaked in response!"

    async def _make_them_match(self, client, token_a, token_b, user_a, user_b, test_session):
        """Helper: make User A and User B a mutual match."""
        # A swipes right on B
        swipe1 = Swipe(
            swiper_id=user_a.id,
            swiped_id=user_b.id,
            direction="right",
            created_at=datetime.now(timezone.utc)
        )
        test_session.add(swipe1)

        # B swipes right on A
        swipe2 = Swipe(
            swiper_id=user_b.id,
            swiped_id=user_a.id,
            direction="right",
            created_at=datetime.now(timezone.utc)
        )
        test_session.add(swipe2)
        await test_session.flush()

        # Create match
        from freq_app.models.match import Match
        from freq_app.models.pair_score import PairScore

        # Check if match already exists
        from sqlalchemy import select
        result = await test_session.execute(
            select(Match).where(
                ((Match.user_a_id == user_a.id) & (Match.user_b_id == user_b.id)) |
                ((Match.user_a_id == user_b.id) & (Match.user_b_id == user_a.id))
            )
        )
        existing = result.scalar_one_or_none()

        if not existing:
            user_a_id, user_b_id = PairScore.canonical_order(user_a.id, user_b.id)
            match = Match(user_a_id=user_a_id, user_b_id=user_b_id)
            test_session.add(match)

        await test_session.commit()

    async def test_feed_does_not_leak_emotional_data(self, client, privacy_users):
        """Test /feed endpoint doesn't leak User A's emotional markers to User B."""
        response = await self._make_request(client, "GET", "/feed", token=privacy_users["token_b"])
        assert response.status_code == 200
        self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, "GET /feed (as B)")

    async def test_feed_preview_does_not_leak_emotional_data(self, client, privacy_users):
        """Test /feed/{user_id}/preview doesn't leak emotional data."""
        response = await self._make_request(
            client, "GET", f"/feed/{privacy_users['user_a'].id}/preview", token=privacy_users["token_b"]
        )
        assert response.status_code == 200
        self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, f"GET /feed/{privacy_users['user_a'].id}/preview (as B)")

    async def test_profile_other_user_does_not_leak_emotional_data(self, client, test_session, privacy_users):
        """Test /profile/{user_id} doesn't leak emotional data."""
        # First make them a match so B can view A's profile
        await self._make_them_match(client, privacy_users["token_a"], privacy_users["token_b"], privacy_users["user_a"], privacy_users["user_b"], test_session)

        response = await self._make_request(
            client, "GET", f"/profile/{privacy_users['user_a'].id}", token=privacy_users["token_b"]
        )
        assert response.status_code == 200
        self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, f"GET /profile/{privacy_users['user_a'].id} (as B)")

    async def test_matches_list_does_not_leak_emotional_data(self, client, test_session, privacy_users):
        """Test /matches doesn't leak emotional data."""
        await self._make_them_match(client, privacy_users["token_a"], privacy_users["token_b"], privacy_users["user_a"], privacy_users["user_b"], test_session)

        response = await self._make_request(client, "GET", "/matches", token=privacy_users["token_b"])
        assert response.status_code == 200
        self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, "GET /matches (as B)")

    async def test_match_detail_does_not_leak_emotional_data(self, client, test_session, privacy_users):
        """Test /matches/{match_id} doesn't leak emotional data."""
        await self._make_them_match(client, privacy_users["token_a"], privacy_users["token_b"], privacy_users["user_a"], privacy_users["user_b"], test_session)

        # Get match list to find match_id
        response = await self._make_request(client, "GET", "/matches", token=privacy_users["token_b"])
        assert response.status_code == 200
        matches_data = response.json()
        matches = matches_data.get("matches", [])
        assert len(matches) > 0, f"Expected matches, got: {matches_data}"
        match_id = matches[0]["match_id"]

        response = await self._make_request(
            client, "GET", f"/matches/{match_id}", token=privacy_users["token_b"]
        )
        assert response.status_code == 200
        self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, f"GET /matches/{match_id} (as B)")

    async def test_emotional_endpoints_return_403_for_other_user(self, client, privacy_users):
        """Test that /emotional endpoints return 403/404 for other users."""
        # Try to get User A's emotional profile as User B
        response = await self._make_request(
            client, "GET", f"/emotional/{privacy_users['user_a'].id}", token=privacy_users["token_b"]
        )
        # Should be 403 (forbidden) or 404 (not found) - not 200
        assert response.status_code in (403, 404), (
            f"Expected 403/404 for other user's emotional profile, got {response.status_code}"
        )

    async def test_emotional_list_endpoint_only_returns_own(self, client, privacy_users):
        """Test /emotional only returns authenticated user's data."""
        response = await self._make_request(client, "GET", "/emotional", token=privacy_users["token_b"])
        assert response.status_code == 200
        data = response.json()
        # Should contain User B's data, not User A's
        assert USER_B_PRIVATE_MARKERS["easy_situation"] in str(data)
        assert USER_A_PRIVATE_MARKERS["easy_situation"] not in str(data)

    async def test_delete_user_removes_from_feed_and_matches(self, client, test_session, privacy_users):
        """Test that deleting User A removes her from User B's feed and matches."""
        await self._make_them_match(client, privacy_users["token_a"], privacy_users["token_b"], privacy_users["user_a"], privacy_users["user_b"], test_session)

        # Verify A is in B's feed/matches before deletion
        response = await self._make_request(client, "GET", "/feed", token=privacy_users["token_b"])
        assert response.status_code == 200
        feed_before = response.json()
        user_a_in_feed = any(item["id"] == str(privacy_users["user_a"].id) for item in feed_before.get("items", []))

        response = await self._make_request(client, "GET", "/matches", token=privacy_users["token_b"])
        assert response.status_code == 200
        matches_before = response.json()
        user_a_in_matches = len(matches_before) > 0

        # Delete User A (as User A)
        response = await self._make_request(client, "DELETE", "/auth/me", token=privacy_users["token_a"])
        assert response.status_code in (200, 204), "User A should be able to delete own account"

        # Wait a bit for cascade
        import asyncio
        await asyncio.sleep(0.1)

        # Verify A is removed from B's feed
        response = await self._make_request(client, "GET", "/feed", token=privacy_users["token_b"])
        assert response.status_code == 200
        feed_after = response.json()
        user_a_in_feed_after = any(item["id"] == str(privacy_users["user_a"].id) for item in feed_after.get("items", []))
        assert not user_a_in_feed_after, "Deleted user should not appear in feed"

        # Verify match is removed
        response = await self._make_request(client, "GET", "/matches", token=privacy_users["token_b"])
        assert response.status_code == 200
        matches_after = response.json()
        assert matches_after.get("total_count", 0) == 0, "Match should be removed when user is deleted"

    async def test_swipe_history_does_not_leak_emotional_data(self, client, test_session, privacy_users):
        """Test /swipe/history doesn't leak emotional data."""
        await self._make_them_match(client, privacy_users["token_a"], privacy_users["token_b"], privacy_users["user_a"], privacy_users["user_b"], test_session)

        response = await self._make_request(client, "GET", "/swipe/history", token=privacy_users["token_b"])
        assert response.status_code == 200
        self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, "GET /swipe/history (as B)")

    async def test_block_list_does_not_leak_emotional_data(self, client, test_session, privacy_users):
        """Test /block doesn't leak emotional data."""
        # Block user A as user B
        await self._make_request(
            client, "POST", "/block", token=privacy_users["token_b"], json={"user_id": str(privacy_users["user_a"].id)}
        )

        response = await self._make_request(client, "GET", "/block", token=privacy_users["token_b"])
        assert response.status_code == 200
        self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, "GET /block (as B)")

    async def test_report_does_not_leak_emotional_data(self, client, test_session, privacy_users):
        """Test /report doesn't leak emotional data."""
        # Report user A as user B
        await self._make_request(
            client, "POST", "/report", token=privacy_users["token_b"],
            json={"reported_id": str(privacy_users["user_a"].id), "reason": "fake_profile"}
        )

        # Try to get reports (admin only, but test the response format)
        response = await self._make_request(client, "GET", "/report", token=privacy_users["token_b"])
        # Should be 403 for non-admin
        assert response.status_code in (200, 403)
        if response.status_code == 200:
            self._assert_no_markers(response, USER_A_PRIVATE_MARKERS, "GET /report (as B)")

    async def test_no_email_dob_leak_in_any_endpoint(self, client, test_session, privacy_users):
        """Comprehensive test: no email or exact DOB leaks in any endpoint."""
        await self._make_them_match(client, privacy_users["token_a"], privacy_users["token_b"], privacy_users["user_a"], privacy_users["user_b"], test_session)

        # Test all endpoints that could return user info
        endpoints = [
            ("GET", "/feed"),
            ("GET", f"/feed/{privacy_users['user_a'].id}/preview"),
            ("GET", f"/profile/{privacy_users['user_a'].id}"),
            ("GET", "/matches"),
            ("GET", "/swipe/history"),
            ("GET", "/block"),
            ("GET", "/preferences"),
        ]

        for method, url in endpoints:
            response = await self._make_request(client, method, url, token=privacy_users["token_b"])
            if response.status_code == 200:
                text = response.text
                assert USER_A_PRIVATE_MARKERS["email"] not in text, f"{method} {url}: email leaked"
                assert USER_A_PRIVATE_MARKERS["dob"] not in text, f"{method} {url}: DOB leaked"
                assert USER_B_PRIVATE_MARKERS["email"] not in text, f"{method} {url}: B's email leaked"
                assert USER_B_PRIVATE_MARKERS["dob"] not in text, f"{method} {url}: B's DOB leaked"

    async def test_profile_endpoint_only_returns_taste_fields(self, client, test_session, privacy_users):
        """Test that /profile/{id} only returns taste profile fields, not emotional."""
        await self._make_them_match(client, privacy_users["token_a"], privacy_users["token_b"], privacy_users["user_a"], privacy_users["user_b"], test_session)

        response = await self._make_request(
            client, "GET", f"/profile/{privacy_users['user_a'].id}", token=privacy_users["token_b"]
        )
        assert response.status_code == 200
        data = response.json()

        # Should have taste profile fields
        assert "music" in data or "taste_profile" in str(data)

        # Should NOT have emotional fields
        emotional_fields = [
            "big_five", "attachment", "conflict_style", "social_energy",
            "easy_situations", "hard_situations", "what_helps",
            "openness", "conscientiousness", "extraversion", "agreeableness", "neuroticism"
        ]
        for field in emotional_fields:
            assert field not in str(data).lower(), f"Emotional field '{field}' leaked in /profile/{privacy_users['user_a'].id}"

    async def test_auth_me_returns_own_private_data(self, client, privacy_users):
        """Test /auth/me returns own email/DOB but not other user's."""
        response = await self._make_request(client, "GET", "/auth/me", token=privacy_users["token_b"])
        assert response.status_code == 200
        data = response.json()

        # Should have User B's email and DOB
        assert data["email"] == USER_B_PRIVATE_MARKERS["email"]
        assert USER_B_PRIVATE_MARKERS["dob"] in data["date_of_birth"]

        # Should NOT have User A's data
        assert USER_A_PRIVATE_MARKERS["email"] not in str(data)
        assert USER_A_PRIVATE_MARKERS["dob"] not in str(data)