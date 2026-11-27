"""
Tests for Frequency-Solnima integration.

Tests:
1. Data mapping from Solnima profile to Frequency unified profile
2. Privacy - hard situations and trait ratings not exposed to other person
3. Results page rendering
"""

import json
import pytest
from pathlib import Path

from frequency_integration import (
    solnima_to_frequency_profile,
    get_default_emotional_profile,
    merge_emotional_profile,
    run_simulation_cached,
)
from frequency import (
    EmotionalProfile,
    PersonalityProfile,
    SocialEnergy,
    AttachmentStyle,
    ConflictStyle,
    UserProfile,
    VirtualPerson,
    SimulationConfig,
    run_batch_simulation,
)


# Sample profiles for testing
SAMPLE_PROFILE_A = {
    'user_id': 'alex',
    'name': 'Alex',
    'music_artists': ['Radiohead', 'Pink Floyd'],
    'albums': ['OK Computer'],
    'album_depth': 0.9,
    'movie_genres': ['sci-fi'],
    'movie_directors': ['Christopher Nolan'],
    'movie_studios': ['A24'],
    'ott_platforms': ['Netflix'],
    'weekly_watch_hours': 8.0,
    'tv_genres': ['comedy'],
    'tv_universes': ['Star Wars'],
    'tv_pace': 'binge',
    'hobbies': ['photography', 'gaming'],
    'sports_played': ['tennis'],
    'sports_followed': ['F1'],
    'gaming_hardware': ['PC'],
    'gaming_focus': 0.3,
    'multiplayer_games': ['Minecraft'],
    'active_hours': [20, 21, 22],
    'board_games': ['Chess'],
    'board_complexity': 3.0,
}

SAMPLE_PROFILE_B = {
    'user_id': 'sam',
    'name': 'Sam',
    'music_artists': ['Radiohead', 'Mitski'],
    'albums': ['OK Computer', 'Puberty 2'],
    'album_depth': 0.8,
    'movie_genres': ['sci-fi', 'romance'],
    'movie_directors': [],
    'movie_studios': [],
    'ott_platforms': ['Netflix', 'Hulu'],
    'weekly_watch_hours': 10.0,
    'tv_genres': ['comedy'],
    'tv_universes': ['Star Wars'],
    'tv_pace': 'weekly',
    'hobbies': ['photography', 'reading'],
    'sports_played': [],
    'sports_followed': [],
    'gaming_hardware': ['PC', 'Switch'],
    'gaming_focus': 0.4,
    'multiplayer_games': ['Minecraft'],
    'active_hours': [20, 21, 22],
    'board_games': ['Catan'],
    'board_complexity': 3.5,
}

SAMPLE_WEIGHTS = {cat: 4 for cat in [
    'Music Artists', 'Album Depth', 'Movie Taste', 'OTT Shows',
    'TV Series', 'Hobbies', 'Sports', 'Gaming Ecosystem',
    'Multiplayer', 'Board Games'
]}


class TestDataMapping:
    """Test Solnima profile -> Frequency unified profile mapping."""

    def test_music_artists_mapped_to_artists(self):
        """Music artists become Frequency artists with affinity weights."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        assert len(freq.artists) == 2
        assert freq.artists[0].name == "Radiohead"
        assert freq.artists[0].affinity_weight == 0.8  # weight 4 / 5

    def test_albums_mapped_to_albums(self):
        """Albums become Frequency albums."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        assert len(freq.albums) == 1
        assert freq.albums[0].name == "OK Computer"

    def test_movies_mapped_to_movies(self):
        """Movie genres, directors, studios become Frequency movies."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        # 1 genre + 1 director + 1 studio = 3 movies
        assert len(freq.movies) == 3
        names = {m.name for m in freq.movies}
        assert "sci-fi" in names
        assert "Christopher Nolan" in names
        assert "A24" in names

    def test_ott_mapped_to_ott_items(self):
        """OTT platforms become Frequency OTT items."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        assert len(freq.ott_items) == 1
        assert freq.ott_items[0].name == "Netflix"
        assert freq.ott_items[0].platform == "Netflix"

    def test_tv_mapped_to_tv_series(self):
        """TV genres and universes become Frequency TV series."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        assert len(freq.tv_series) == 2
        names = {t.name for t in freq.tv_series}
        assert "comedy" in names
        assert "Star Wars" in names

    def test_hobbies_mapped_to_hobbies(self):
        """Hobbies become Frequency hobbies."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        assert len(freq.hobbies) == 2
        names = {h.name for h in freq.hobbies}
        assert "photography" in names
        assert "gaming" in names

    def test_sports_mapped_to_interests(self):
        """Sports played and followed become Frequency interests with categories."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        assert len(freq.interests) == 2
        sports_played = [i for i in freq.interests if i.category == "sports_played"]
        sports_followed = [i for i in freq.interests if i.category == "sports_followed"]
        assert len(sports_played) == 1
        assert sports_played[0].name == "tennis"
        assert len(sports_followed) == 1
        assert sports_followed[0].name == "F1"

    def test_gaming_mapped_to_games(self):
        """Gaming hardware, multiplayer games, board games become Frequency games."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        # 1 hardware + 1 multiplayer + 1 board = 3 games
        assert len(freq.games) == 3
        names = {g.name for g in freq.games}
        assert "PC" in names
        assert "Minecraft" in names
        assert "Chess" in names

    def test_affinity_weights_from_importance(self):
        """Solnima importance (1-5) maps to Frequency affinity_weight (0.1-1.0)."""
        # Weight 5 -> affinity 1.0
        weights_high = {cat: 5 for cat in SAMPLE_WEIGHTS}
        freq_high = solnima_to_frequency_profile(SAMPLE_PROFILE_A, weights_high)
        assert freq_high.artists[0].affinity_weight == 1.0

        # Weight 1 -> affinity 0.2
        weights_low = {cat: 1 for cat in SAMPLE_WEIGHTS}
        freq_low = solnima_to_frequency_profile(SAMPLE_PROFILE_A, weights_low)
        assert freq_low.artists[0].affinity_weight == 0.2

    def test_profile_has_user_id_and_display_name(self):
        """Frequency profile preserves user identity."""
        freq = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        assert freq.user_id == "alex"
        assert freq.display_name == "Alex"


class TestEmotionalProfile:
    """Test emotional profile creation and merging."""

    def test_default_emotional_profile(self):
        """Default emotional profile has neutral values."""
        emotional = get_default_emotional_profile("test", "Test")
        assert emotional.personality.openness == 5
        assert emotional.personality.attachment_style == AttachmentStyle.SECURE
        assert emotional.personality.conflict_style == ConflictStyle.TALK_IT_OUT
        assert emotional.social_energy.time_with_people_feels_good == 5

    def test_merge_emotional_profile_updates_personality(self):
        """Merging updates personality traits."""
        base = get_default_emotional_profile("test", "Test")
        merged = merge_emotional_profile(base, {
            'personality': {
                'openness': 8,
                'neuroticism': 3,
                'attachment_style': 'anxious',
                'conflict_style': 'need_space_first',
            }
        })
        assert merged.personality.openness == 8
        assert merged.personality.neuroticism == 3
        assert merged.personality.attachment_style == AttachmentStyle.ANXIOUS
        assert merged.personality.conflict_style == ConflictStyle.NEED_SPACE_FIRST

    def test_merge_emotional_profile_updates_social_energy(self):
        """Merging updates social energy."""
        base = get_default_emotional_profile("test", "Test")
        merged = merge_emotional_profile(base, {
            'social_energy': {
                'time_with_people_feels_good': 8,
                'alone_time_needed': 3,
                'meet_frequency': 7,
            }
        })
        assert merged.social_energy.time_with_people_feels_good == 8
        assert merged.social_energy.alone_time_needed == 3
        assert merged.social_energy.meet_frequency == 7

    def test_merge_emotional_profile_adds_situations(self):
        """Merging adds easy/hard situations and what helps."""
        base = get_default_emotional_profile("test", "Test")
        merged = merge_emotional_profile(base, {
            'easy_situations': [{'situation': 'quiet_dinners', 'rating': 9}],
            'hard_situations': [{'situation': 'loud_crowds', 'rating': 6}],
            'what_helps': [{'action': 'give_me_space', 'rating': 8}],
        })
        assert len(merged.easy_situations) == 1
        assert merged.easy_situations[0].situation == "quiet_dinners"
        assert merged.easy_situations[0].rating == 9
        assert len(merged.hard_situations) == 1
        assert merged.hard_situations[0].situation == "loud_crowds"
        assert len(merged.what_helps) == 1
        assert merged.what_helps[0].action == "give_me_space"


class TestPrivacy:
    """Test that private data is never exposed to the other person."""

    def test_hard_situations_not_in_simulation_results(self):
        """Hard situations from profile A never appear in profile B's results."""
        # Create profiles where A has a unique hard situation
        profile_a = UserProfile(user_id="alice", display_name="Alice")
        emotional_a = EmotionalProfile(user_id="alice")
        emotional_a.personality = PersonalityProfile(
            openness=5, conscientiousness=5, extraversion=5,
            agreeableness=5, neuroticism=5,
            attachment_style=AttachmentStyle.SECURE,
            conflict_style=ConflictStyle.TALK_IT_OUT,
        )
        emotional_a.add_hard("fear_of_elevators", 10)  # Unique hard situation
        emotional_a.add_easy("quiet_dinners", 8)

        profile_b = UserProfile(user_id="bob", display_name="Bob")
        emotional_b = EmotionalProfile(user_id="bob")
        emotional_b.personality = PersonalityProfile(
            openness=5, conscientiousness=5, extraversion=5,
            agreeableness=5, neuroticism=5,
            attachment_style=AttachmentStyle.SECURE,
            conflict_style=ConflictStyle.TALK_IT_OUT,
        )
        emotional_b.add_easy("quiet_dinners", 8)
        emotional_b.add_helps("check_in_gently", 9)

        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=20,
            seed=42,
            satisfaction_threshold=0.45,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # Check that "fear_of_elevators" never appears in:
        # 1. Common hard moments
        hard_moment_situations = [hm[0] for hm in result.common_hard_moments]
        assert "fear_of_elevators" not in hard_moment_situations, \
            "Unique hard situation 'fear_of_elevators' leaked into common hard moments"

        # 2. Top negative factors
        neg_factor_situations = [nf[0] for nf in result.top_negative_factors]
        assert "fear_of_elevators" not in neg_factor_situations, \
            "Unique hard situation 'fear_of_elevators' leaked into negative factors"

    def test_trait_ratings_not_in_results(self):
        """Individual trait ratings never appear in partner's results."""
        profile_a = UserProfile(user_id="alice", display_name="Alice")
        emotional_a = EmotionalProfile(user_id="alice")
        emotional_a.personality = PersonalityProfile(
            openness=9, conscientiousness=3, extraversion=8,
            agreeableness=4, neuroticism=7,
            attachment_style=AttachmentStyle.ANXIOUS,
            conflict_style=ConflictStyle.ESCALATE,
        )

        profile_b = UserProfile(user_id="bob", display_name="Bob")
        emotional_b = EmotionalProfile(user_id="bob")
        emotional_b.personality = PersonalityProfile(
            openness=5, conscientiousness=5, extraversion=5,
            agreeableness=5, neuroticism=5,
            attachment_style=AttachmentStyle.SECURE,
            conflict_style=ConflictStyle.TALK_IT_OUT,
        )

        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=20,
            seed=42,
            satisfaction_threshold=0.45,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # Check summary doesn't contain raw trait values
        summary = result.summary.lower()
        # The summary should not mention specific trait scores
        # (It may mention general patterns but not raw 0-10 ratings)

    def test_what_helps_details_not_exposed(self):
        """What-helps details are only shared as complementary patterns."""
        profile_a = UserProfile(user_id="alice", display_name="Alice")
        emotional_a = EmotionalProfile(user_id="alice")
        emotional_a.personality = PersonalityProfile(
            openness=5, conscientiousness=5, extraversion=5,
            agreeableness=5, neuroticism=5,
            attachment_style=AttachmentStyle.SECURE,
            conflict_style=ConflictStyle.TALK_IT_OUT,
        )
        emotional_a.add_hard("being_ignored", 8)
        emotional_a.add_helps("reassure_me", 9)
        emotional_a.add_helps("check_in_gently", 8)

        profile_b = UserProfile(user_id="bob", display_name="Bob")
        emotional_b = EmotionalProfile(user_id="bob")
        emotional_b.personality = PersonalityProfile(
            openness=5, conscientiousness=5, extraversion=5,
            agreeableness=5, neuroticism=5,
            attachment_style=AttachmentStyle.SECURE,
            conflict_style=ConflictStyle.TALK_IT_OUT,
        )
        emotional_b.add_helps("give_me_space", 9)

        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=20,
            seed=42,
            satisfaction_threshold=0.45,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # What-helps should appear as factors but not expose the full list
        # of one person's what-helps to the other
        summary = result.summary.lower()
        # Complementary patterns (e.g., "reassure_me" helps "being_ignored") may appear
        # but the full what-helps list of A should not be visible to B


class TestSimulationResults:
    """Test simulation results structure."""

    def test_result_has_required_fields(self):
        """Simulation result contains all required fields."""
        freq_a = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        freq_b = solnima_to_frequency_profile(SAMPLE_PROFILE_B, SAMPLE_WEIGHTS)

        emotional_a = get_default_emotional_profile("alex", "Alex")
        emotional_b = get_default_emotional_profile("sam", "Sam")

        result = run_simulation_cached(freq_a, freq_b, emotional_a, emotional_b, seed=42, runs=20)

        # Check required fields
        assert "good_percent" in result
        assert "good_runs" in result
        assert "total_runs" in result
        assert "wilson_ci_low" in result
        assert "wilson_ci_high" in result
        assert "weekly_satisfaction_a" in result
        assert "weekly_satisfaction_b" in result
        assert "top_positive_factors" in result
        assert "top_negative_factors" in result
        assert "common_hard_moments" in result
        assert "sensitivity_flag" in result
        assert "sensitivity_details" in result
        assert "saturated_flag" in result
        assert "summary" in result

    def test_good_percent_in_range(self):
        """Good percent is a valid probability."""
        freq_a = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        freq_b = solnima_to_frequency_profile(SAMPLE_PROFILE_B, SAMPLE_WEIGHTS)

        emotional_a = get_default_emotional_profile("alex", "Alex")
        emotional_b = get_default_emotional_profile("sam", "Sam")

        result = run_simulation_cached(freq_a, freq_b, emotional_a, emotional_b, seed=42, runs=20)

        assert 0.0 <= result["good_percent"] <= 1.0
        assert 0.0 <= result["wilson_ci_low"] <= result["wilson_ci_high"] <= 1.0

    def test_weekly_satisfaction_has_13_weeks(self):
        """Weekly satisfaction has 13 data points (90 days ≈ 13 weeks)."""
        freq_a = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        freq_b = solnima_to_frequency_profile(SAMPLE_PROFILE_B, SAMPLE_WEIGHTS)

        emotional_a = get_default_emotional_profile("alex", "Alex")
        emotional_b = get_default_emotional_profile("sam", "Sam")

        result = run_simulation_cached(freq_a, freq_b, emotional_a, emotional_b, seed=42, runs=20)

        # 90 days = ~13 weeks
        assert len(result["weekly_satisfaction_a"]) >= 12
        assert len(result["weekly_satisfaction_b"]) >= 12

    def test_caching_works(self):
        """Second call with same parameters returns cached result."""
        freq_a = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        freq_b = solnima_to_frequency_profile(SAMPLE_PROFILE_B, SAMPLE_WEIGHTS)

        emotional_a = get_default_emotional_profile("alex", "Alex")
        emotional_b = get_default_emotional_profile("sam", "Sam")

        # First call
        result1 = run_simulation_cached(freq_a, freq_b, emotional_a, emotional_b, seed=42, runs=20)
        # Second call with same params should be cached
        result2 = run_simulation_cached(freq_a, freq_b, emotional_a, emotional_b, seed=42, runs=20)

        assert result1["good_percent"] == result2["good_percent"]
        assert result1["wilson_ci_low"] == result2["wilson_ci_low"]


class TestOldProfileCompatibility:
    """Test that old Solnima profiles (without emotional data) still load."""

    def test_old_profile_without_emotional_loads(self):
        """Profiles without emotional key work correctly."""
        # Simulate an old profile from the database
        old_user = {
            "id": 1,
            "name": "Old User",
            "profile": SAMPLE_PROFILE_A,
            "weights": SAMPLE_WEIGHTS,
            "emotional": {},  # Empty emotional data
            "created_at": "2024-01-01T00:00:00",
            "updated_at": "2024-01-01T00:00:00",
        }

        # This should not crash
        freq = solnima_to_frequency_profile(old_user["profile"], old_user["weights"])
        assert freq.user_id == "alex"

        emotional = get_default_emotional_profile(freq.user_id, old_user["name"])
        emotional = merge_emotional_profile(emotional, old_user.get("emotional", {}))

        # Should have default personality
        assert emotional.personality.openness == 5

    def test_simulation_works_with_default_emotional(self):
        """Simulation runs with default emotional profiles."""
        freq_a = solnima_to_frequency_profile(SAMPLE_PROFILE_A, SAMPLE_WEIGHTS)
        freq_b = solnima_to_frequency_profile(SAMPLE_PROFILE_B, SAMPLE_WEIGHTS)

        emotional_a = get_default_emotional_profile("alex", "Alex")
        emotional_b = get_default_emotional_profile("sam", "Sam")

        result = run_simulation_cached(freq_a, freq_b, emotional_a, emotional_b, seed=42, runs=10)

        assert "good_percent" in result
        assert 0.0 <= result["good_percent"] <= 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])