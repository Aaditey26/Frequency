"""
Tests for the Emotional Profile module.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from frequency.emotional import (
    EmotionalProfile,
    PersonalityProfile,
    SocialEnergy,
    VirtualPerson,
    AttachmentStyle,
    ConflictStyle,
    DEFAULT_EASY_SITUATIONS,
    DEFAULT_HARD_SITUATIONS,
    DEFAULT_WHAT_HELPS,
)
from frequency.models import UserProfile


class TestPersonalityProfile:
    def test_default_values(self):
        p = PersonalityProfile()
        assert p.openness == 5
        assert p.conscientiousness == 5
        assert p.extraversion == 5
        assert p.agreeableness == 5
        assert p.neuroticism == 5
        assert p.attachment_style == AttachmentStyle.SECURE
        assert p.conflict_style == ConflictStyle.TALK_IT_OUT

    def test_custom_values(self):
        p = PersonalityProfile(
            openness=8,
            conscientiousness=7,
            extraversion=6,
            agreeableness=9,
            neuroticism=3,
            attachment_style=AttachmentStyle.ANXIOUS,
            conflict_style=ConflictStyle.NEED_SPACE_FIRST,
        )
        assert p.openness == 8
        assert p.attachment_style == AttachmentStyle.ANXIOUS
        assert p.conflict_style == ConflictStyle.NEED_SPACE_FIRST

    def test_emotional_stability(self):
        p = PersonalityProfile(neuroticism=0)
        assert p.emotional_stability() == 1.0
        p = PersonalityProfile(neuroticism=10)
        assert p.emotional_stability() == 0.0
        p = PersonalityProfile(neuroticism=5)
        assert p.emotional_stability() == 0.5


class TestSocialEnergy:
    def test_default_values(self):
        se = SocialEnergy()
        assert se.time_with_people_feels_good == 5
        assert se.alone_time_needed == 5
        assert se.meet_frequency == 5

    def test_custom_values(self):
        se = SocialEnergy(
            time_with_people_feels_good=8,
            alone_time_needed=3,
            meet_frequency=7,
        )
        assert se.time_with_people_feels_good == 8
        assert se.alone_time_needed == 3
        assert se.meet_frequency == 7


class TestEmotionalProfile:
    def test_creation_with_defaults(self):
        ep = EmotionalProfile(user_id="test_user")
        assert ep.user_id == "test_user"
        assert isinstance(ep.personality, PersonalityProfile)
        assert isinstance(ep.social_energy, SocialEnergy)
        assert ep.easy_situations == []
        assert ep.hard_situations == []
        assert ep.what_helps == []

    def test_add_easy_situation(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_easy("quiet_dinners", 8)
        assert len(ep.easy_situations) == 1
        assert ep.easy_situations[0].situation == "quiet_dinners"
        assert ep.easy_situations[0].rating == 8

    def test_add_hard_situation(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_hard("loud_crowds", 9)
        assert len(ep.hard_situations) == 1
        assert ep.hard_situations[0].situation == "loud_crowds"
        assert ep.hard_situations[0].rating == 9

    def test_add_helps(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_helps("give_me_space", 10)
        assert len(ep.what_helps) == 1
        assert ep.what_helps[0].action == "give_me_space"
        assert ep.what_helps[0].rating == 10

    def test_update_existing_easy(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_easy("quiet_dinners", 5)
        ep.add_easy("quiet_dinners", 9)
        assert len(ep.easy_situations) == 1
        assert ep.easy_situations[0].rating == 9

    def test_remove_easy(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_easy("quiet_dinners", 8)
        ep.add_easy("planned_dates", 7)
        assert ep.remove_easy("quiet_dinners") is True
        assert len(ep.easy_situations) == 1
        assert ep.easy_situations[0].situation == "planned_dates"
        assert ep.remove_easy("nonexistent") is False

    def test_get_easy_rating_default(self):
        ep = EmotionalProfile(user_id="test_user")
        assert ep.get_easy_rating("quiet_dinners") == 5  # default

    def test_get_easy_rating_set(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_easy("quiet_dinners", 8)
        assert ep.get_easy_rating("quiet_dinners") == 8

    def test_get_hard_rating_default(self):
        ep = EmotionalProfile(user_id="test_user")
        assert ep.get_hard_rating("loud_crowds") == 5  # default

    def test_get_helps_rating_default(self):
        ep = EmotionalProfile(user_id="test_user")
        assert ep.get_helps_rating("give_me_space") == 5  # default

    def test_rating_clamping(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_easy("test", 15)  # Should clamp to 10
        assert ep.easy_situations[0].rating == 10
        ep.add_easy("test2", 0)  # Should clamp to 1
        assert ep.easy_situations[1].rating == 1

    def test_parse_pasted_list_easy(self):
        ep = EmotionalProfile(user_id="test_user")
        parsed = ep.parse_pasted_list("quiet_dinners:8, planned_dates:6", "easy")
        assert len(parsed) == 2
        assert parsed[0] == ("quiet_dinners", 8)
        assert parsed[1] == ("planned_dates", 6)

    def test_parse_pasted_list_hard(self):
        ep = EmotionalProfile(user_id="test_user")
        parsed = ep.parse_pasted_list("loud_crowds:9, long_phone_calls:7", "hard")
        assert len(parsed) == 2
        assert parsed[0] == ("loud_crowds", 9)
        assert parsed[1] == ("long_phone_calls", 7)

    def test_parse_pasted_list_helps(self):
        ep = EmotionalProfile(user_id="test_user")
        parsed = ep.parse_pasted_list("give_me_space:10, check_in_gently:8", "helps")
        assert len(parsed) == 2
        assert parsed[0] == ("give_me_space", 10)
        assert parsed[1] == ("check_in_gently", 8)

    def test_parse_pasted_list_invalid_rating(self):
        ep = EmotionalProfile(user_id="test_user")
        parsed = ep.parse_pasted_list("quiet_dinners:abc, planned_dates", "easy")
        assert len(parsed) == 2
        assert parsed[0][1] == 5  # default for invalid
        assert parsed[1][1] == 5  # default for missing

    def test_serialization(self):
        ep = EmotionalProfile(user_id="test_user")
        ep.add_easy("quiet_dinners", 8)
        ep.add_hard("loud_crowds", 7)
        ep.add_helps("give_me_space", 9)
        ep.personality.openness = 8
        ep.personality.attachment_style = AttachmentStyle.ANXIOUS
        ep.notes = "Test notes"

        data = ep.model_dump(mode="json")
        assert data["user_id"] == "test_user"
        assert data["personality"]["openness"] == 8
        assert data["personality"]["attachment_style"] == "anxious"
        assert len(data["easy_situations"]) == 1
        assert data["easy_situations"][0]["situation"] == "quiet_dinners"
        assert data["easy_situations"][0]["rating"] == 8
        assert data["notes"] == "Test notes"

    def test_deserialization(self):
        data = {
            "user_id": "test_user",
            "personality": {
                "openness": 8,
                "attachment_style": "anxious",
                "conflict_style": "need_space_first",
            },
            "easy_situations": [{"situation": "quiet_dinners", "rating": 8}],
            "hard_situations": [{"situation": "loud_crowds", "rating": 7}],
            "what_helps": [{"action": "give_me_space", "rating": 9}],
            "notes": "Test notes",
        }
        ep = EmotionalProfile.model_validate(data)
        assert ep.user_id == "test_user"
        assert ep.personality.openness == 8
        assert ep.personality.attachment_style == AttachmentStyle.ANXIOUS
        assert ep.personality.conflict_style == ConflictStyle.NEED_SPACE_FIRST
        assert ep.get_easy_rating("quiet_dinners") == 8
        assert ep.get_hard_rating("loud_crowds") == 7
        assert ep.get_helps_rating("give_me_space") == 9
        assert ep.notes == "Test notes"


class TestVirtualPerson:
    def test_from_profiles(self):
        taste_profile = UserProfile(
            user_id="test_user",
            display_name="Test User",
            games=[],
            movies=[],
            artists=[],
        )
        emotional_profile = EmotionalProfile(user_id="test_user")
        emotional_profile.personality.neuroticism = 3  # High emotional stability
        emotional_profile.personality.agreeableness = 8
        emotional_profile.add_easy("quiet_dinners", 8)
        emotional_profile.add_hard("loud_crowds", 7)
        emotional_profile.add_helps("give_me_space", 9)

        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        assert vp.user_id == "test_user"
        assert vp.display_name == "Test User"
        assert vp.easy_situations["quiet_dinners"] == 8
        assert vp.hard_situations["loud_crowds"] == 7
        assert vp.what_helps["give_me_space"] == 9
        # Check mood parameters derived from personality
        assert vp.mood_sigma > 0.1  # Low neuroticism -> lower sigma
        assert vp.mood_theta > 0.05  # High emotional stability -> faster recovery

    def test_mood_step(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        initial_mood = vp.mood
        new_mood = vp.mood_step(event_push=0.0, noise=0.0)
        # With zero noise and zero push, mood should move toward mu
        assert new_mood != initial_mood or vp.mood_mu == initial_mood

    def test_mood_step_clamping(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        vp.mood = 0.9
        vp.mood_step(event_push=0.5, noise=0.0)  # Would exceed 1.0
        assert vp.mood <= 1.0

        vp.mood = -0.9
        vp.mood_step(event_push=-0.5, noise=0.0)  # Would go below -1.0
        assert vp.mood >= -1.0

    def test_event_push_from_situation_easy(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        emotional_profile.add_easy("quiet_dinners", 10)
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        push = vp.event_push_from_situation("quiet_dinners", is_easy=True)
        assert push > 0  # Positive push for easy situation
        assert push == 10 * 0.02  # intensity * 0.02

    def test_event_push_from_situation_hard(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        emotional_profile.add_hard("loud_crowds", 10)
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        push = vp.event_push_from_situation("loud_crowds", is_easy=False)
        assert push < 0  # Negative push for hard situation
        assert push == -10 * 0.02

    def test_event_push_from_situation_with_helps(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        emotional_profile.add_hard("loud_crowds", 10)
        emotional_profile.add_helps("give_me_space", 10)  # Max help
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        push_without_help = vp.event_push_from_situation("loud_crowds", is_easy=False)
        push_with_help = vp.event_push_from_situation("loud_crowds", is_easy=False, partner_response="give_me_space")

        # With help, negative push should be reduced
        assert push_with_help > push_without_help  # Less negative
        # Max help (10) reduces by 80%
        assert abs(push_with_help) < abs(push_without_help) * 0.3

    def test_update_liking_comfort(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        initial_liking = vp.liking
        initial_comfort = vp.comfort

        # Good interaction
        vp.update_liking_comfort(0.5, was_hard=False, partner_helped=False)
        assert vp.liking > initial_liking
        assert vp.comfort > initial_comfort

        # Hard situation without help
        vp.update_liking_comfort(-0.3, was_hard=True, partner_helped=False)
        assert vp.comfort < initial_comfort

        # Hard situation with help
        vp2 = VirtualPerson.from_profiles(taste_profile, emotional_profile)
        vp2.update_liking_comfort(-0.3, was_hard=True, partner_helped=True)
        assert vp2.comfort > vp.comfort  # Less comfort loss

    def test_satisfaction(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        # Neutral state
        sat = vp.satisfaction()
        assert 0.0 <= sat <= 1.0

        # Positive state
        vp.liking = 1.0
        vp.comfort = 1.0
        vp.mood = 1.0
        sat = vp.satisfaction()
        assert sat > 0.5

        # Negative state with conflicts
        vp.liking = -1.0
        vp.comfort = -1.0
        vp.mood = -1.0
        vp.unresolved_conflicts = 5
        sat = vp.satisfaction()
        assert sat == 0.0

    def test_wants_to_continue(self):
        taste_profile = UserProfile(user_id="test_user", display_name="Test User")
        emotional_profile = EmotionalProfile(user_id="test_user")
        vp = VirtualPerson.from_profiles(taste_profile, emotional_profile)

        # Default should want to continue (satisfaction > 0.3, liking > -0.3)
        assert vp.wants_to_continue() is True

        vp.liking = -0.5
        assert vp.wants_to_continue() is False

        vp.liking = 0.0
        vp.comfort = -1.0
        vp.mood = -1.0
        assert vp.wants_to_continue() is False


class TestEmotionalProfileIntegration:
    def test_save_and_load_unified_profile(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            temp_path = Path(f.name)

        try:
            # Create taste profile
            taste = UserProfile(
                user_id="test_user",
                display_name="Test User",
                games=[],
                movies=[],
                artists=[],
            )

            # Create emotional profile
            emotional = EmotionalProfile(user_id="test_user")
            emotional.personality.openness = 8
            emotional.add_easy("quiet_dinners", 8)

            # Merge and save
            merged = taste.model_dump(mode="json")
            merged.update(emotional.model_dump(mode="json", exclude={"user_id"}))

            with open(temp_path, "w") as f:
                json.dump(merged, f)

            # Load back
            with open(temp_path) as f:
                loaded = json.load(f)

            # Verify both parts present
            assert loaded["user_id"] == "test_user"
            assert loaded["display_name"] == "Test User"
            assert loaded["personality"]["openness"] == 8
            assert loaded["easy_situations"][0]["situation"] == "quiet_dinners"
            assert loaded["easy_situations"][0]["rating"] == 8

        finally:
            temp_path.unlink(missing_ok=True)

    def test_load_existing_emotional_profile(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            temp_path = Path(f.name)

        try:
            emotional = EmotionalProfile(user_id="test_user")
            emotional.personality.openness = 7
            emotional.add_easy("planned_dates", 9)

            with open(temp_path, "w") as f:
                json.dump(emotional.model_dump(mode="json"), f)

            loaded = EmotionalProfile.model_validate(json.load(open(temp_path)))
            assert loaded.user_id == "test_user"
            assert loaded.personality.openness == 7
            assert loaded.get_easy_rating("planned_dates") == 9

        finally:
            temp_path.unlink(missing_ok=True)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])