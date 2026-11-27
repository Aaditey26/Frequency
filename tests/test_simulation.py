"""
Tests for the Simulation module.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from frequency import (
    VirtualPerson,
    EmotionalProfile,
    UserProfile,
    SimulationConfig,
    run_batch_simulation,
    generate_conversation_starters,
)
from frequency.simulation.batch import BatchResult
from frequency.simulation.relationship import generate_calendar, simulate_relationship, DayEvent, DayType


class TestSimulationCalibration:
    """Tests for calibration ordering and expected ranges."""

    @pytest.fixture
    def well_matched_pair(self):
        with open("examples/calibration_well_matched.json") as f:
            data_a = json.load(f)
        with open("examples/calibration_well_matched_b.json") as f:
            data_b = json.load(f)
        profile_a = UserProfile.model_validate(data_a)
        profile_b = UserProfile.model_validate(data_b)
        emotional_a = EmotionalProfile.model_validate(data_a)
        emotional_b = EmotionalProfile.model_validate(data_b)
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)
        return person_a, person_b, profile_a, profile_b

    @pytest.fixture
    def mixed_pair(self):
        with open("examples/calibration_mixed.json") as f:
            data_a = json.load(f)
        with open("examples/calibration_mixed_b.json") as f:
            data_b = json.load(f)
        profile_a = UserProfile.model_validate(data_a)
        profile_b = UserProfile.model_validate(data_b)
        emotional_a = EmotionalProfile.model_validate(data_a)
        emotional_b = EmotionalProfile.model_validate(data_b)
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)
        return person_a, person_b, profile_a, profile_b

    @pytest.fixture
    def clashing_pair(self):
        with open("examples/calibration_clashing.json") as f:
            data_a = json.load(f)
        with open("examples/calibration_clashing_b.json") as f:
            data_b = json.load(f)
        profile_a = UserProfile.model_validate(data_a)
        profile_b = UserProfile.model_validate(data_b)
        emotional_a = EmotionalProfile.model_validate(data_a)
        emotional_b = EmotionalProfile.model_validate(data_b)
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)
        return person_a, person_b, profile_a, profile_b

    def test_calibration_ordering(self, well_matched_pair, mixed_pair, clashing_pair):
        """Test that well-matched > mixed > clashing by a margin."""
        config = SimulationConfig(
            num_runs=100,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        # Run simulations
        wm_result = run_batch_simulation(*well_matched_pair, config, seed=42)
        mx_result = run_batch_simulation(*mixed_pair, config, seed=42)
        cl_result = run_batch_simulation(*clashing_pair, config, seed=42)

        # Well-matched should be significantly higher than mixed
        assert wm_result.good_percent > mx_result.good_percent + 0.10, \
            f"Well-matched ({wm_result.good_percent:.1%}) not > mixed ({mx_result.good_percent:.1%}) by 10pp"

        # Mixed should be significantly higher than clashing
        assert mx_result.good_percent > cl_result.good_percent + 0.10, \
            f"Mixed ({mx_result.good_percent:.1%}) not > clashing ({cl_result.good_percent:.1%}) by 10pp"

    def test_calibration_ranges(self, well_matched_pair, mixed_pair, clashing_pair):
        """Test that calibration pairs fall in expected ranges."""
        config = SimulationConfig(
            num_runs=200,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        wm_result = run_batch_simulation(*well_matched_pair, config, seed=42)
        mx_result = run_batch_simulation(*mixed_pair, config, seed=42)
        cl_result = run_batch_simulation(*clashing_pair, config, seed=42)

        # Well-matched: 60-90%
        assert 0.60 <= wm_result.good_percent <= 0.90, \
            f"Well-matched {wm_result.good_percent:.1%} not in [60%, 90%]"

        # Mixed: 30-65%
        assert 0.30 <= mx_result.good_percent <= 0.65, \
            f"Mixed {mx_result.good_percent:.1%} not in [30%, 65%]"

        # Clashing: 5-30%
        assert 0.05 <= cl_result.good_percent <= 0.30, \
            f"Clashing {cl_result.good_percent:.1%} not in [5%, 30%]"

    def test_no_saturation_on_calibration_set(self, well_matched_pair, mixed_pair, clashing_pair):
        """Test that no calibration pair is saturated (>95% or <5%)."""
        config = SimulationConfig(
            num_runs=200,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        wm_result = run_batch_simulation(*well_matched_pair, config, seed=42)
        mx_result = run_batch_simulation(*mixed_pair, config, seed=42)
        cl_result = run_batch_simulation(*clashing_pair, config, seed=42)

        for name, result in [("Well-Matched", wm_result), ("Mixed", mx_result), ("Clashing", cl_result)]:
            assert not result.saturated_flag, \
                f"{name} pair is saturated (good%={result.good_percent:.1%})"


class TestDriftFree:
    """Tests for drift-free simulation (no built-in upward drift)."""

    def test_neutral_pair_stays_flat(self):
        """Test that a neutral pair with no events stays flat on average."""
        # Create minimal profiles with no easy/hard situations
        profile_a = UserProfile(user_id="neutral_a", display_name="Neutral A")
        profile_b = UserProfile(user_id="neutral_b", display_name="Neutral B")

        emotional_a = EmotionalProfile(user_id="neutral_a")
        emotional_b = EmotionalProfile(user_id="neutral_b")

        # Neutral personality (all 5s)
        emotional_a.personality.openness = 5
        emotional_a.personality.conscientiousness = 5
        emotional_a.personality.extraversion = 5
        emotional_a.personality.agreeableness = 5
        emotional_a.personality.neuroticism = 5

        emotional_b.personality.openness = 5
        emotional_b.personality.conscientiousness = 5
        emotional_b.personality.extraversion = 5
        emotional_b.personality.agreeableness = 5
        emotional_b.personality.neuroticism = 5

        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        # Create a calendar with only NORMAL days (no situations)
        calendar = []
        for day in range(1, 91):
            calendar.append(DayEvent(
                day=day,
                day_type=DayType.NORMAL,
                description="Normal",
                situation=None,
                is_easy_a=None,
                is_easy_b=None,
                partner_response_a=None,
                partner_response_b=None,
            ))

        config = SimulationConfig(
            num_runs=50,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        # Run multiple simulations and check average final satisfaction
        results = []
        for i in range(20):
            result = simulate_relationship(
                person_a, person_b, profile_a, profile_b,
                calendar=calendar,
                seed=42 + i * 1000,
            )
            avg_sat = (result.final_satisfaction_a + result.final_satisfaction_b) / 2
            results.append(avg_sat)

        avg_final_sat = sum(results) / len(results)
        # Should stay around 0.45 (neutral baseline) - not drift up to 0.7+
        assert 0.40 <= avg_final_sat <= 0.55, \
            f"Neutral pair satisfaction drifted to {avg_final_sat:.2f} (expected ~0.45)"

        # Weekly satisfaction should be flat (no upward trend)
        # Check that week 12 is not significantly higher than week 1
        # (This is tested implicitly by the final satisfaction being near baseline)


class TestSeedReproducibility:
    """Tests for seed reproducibility."""

    def test_same_seed_produces_same_results(self):
        """Test that same seed produces identical results."""
        with open("examples/calibration_well_matched.json") as f:
            data_a = json.load(f)
        with open("examples/calibration_mixed.json") as f:
            data_b = json.load(f)

        profile_a = UserProfile.model_validate(data_a)
        profile_b = UserProfile.model_validate(data_b)
        emotional_a = EmotionalProfile.model_validate(data_a)
        emotional_b = EmotionalProfile.model_validate(data_b)
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=10,
            seed=12345,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        result1 = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=12345)
        result2 = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=12345)

        assert result1.good_runs == result2.good_runs
        assert result1.good_percent == result2.good_percent
        assert result1.weekly_satisfaction_a == result2.weekly_satisfaction_a
        assert result1.weekly_satisfaction_b == result2.weekly_satisfaction_b

    def test_different_seeds_produce_different_results(self):
        """Test that different seeds produce different results."""
        with open("examples/calibration_well_matched.json") as f:
            data_a = json.load(f)
        with open("examples/calibration_mixed.json") as f:
            data_b = json.load(f)

        profile_a = UserProfile.model_validate(data_a)
        profile_b = UserProfile.model_validate(data_b)
        emotional_a = EmotionalProfile.model_validate(data_a)
        emotional_b = EmotionalProfile.model_validate(data_b)
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=10,
            seed=12345,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        result1 = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=12345)
        result2 = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=54321)

        # Results should differ (at least one metric)
        assert result1.good_runs != result2.good_runs or \
               result1.weekly_satisfaction_a != result2.weekly_satisfaction_a


class TestPrivacy:
    """Tests for privacy - hard situations not exposed in partner reports."""

    def test_unique_hard_situation_not_in_partner_report(self):
        """Test that a unique hard situation ('fear_of_elevators') never appears in partner's report."""
        # Create a profile with a unique hard situation
        profile_a = UserProfile(user_id="alice", display_name="Alice")
        emotional_a = EmotionalProfile(user_id="alice")
        emotional_a.add_hard("fear_of_elevators", 10)
        emotional_a.add_easy("quiet_dinners", 8)

        profile_b = UserProfile(user_id="bob", display_name="Bob")
        emotional_b = EmotionalProfile(user_id="bob")
        emotional_b.add_easy("quiet_dinners", 8)
        emotional_b.add_helps("check_in_gently", 9)

        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=20,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # Check that "fear_of_elevators" never appears in:
        # 1. Common hard moments (conversation starters)
        hard_moment_situations = [hm[0] for hm in result.common_hard_moments]
        assert "fear_of_elevators" not in hard_moment_situations, \
            "Unique hard situation 'fear_of_elevators' leaked into common hard moments"

        # 2. Top negative factors
        neg_factor_situations = [nf[0] for nf in result.top_negative_factors]
        assert "fear_of_elevators" not in neg_factor_situations, \
            "Unique hard situation 'fear_of_elevators' leaked into negative factors"

        # 3. Conversation starters (phrasing should not contain it)
        from frequency.simulation.batch import generate_conversation_starters
        starters = generate_conversation_starters(result.common_hard_moments)
        for starter in starters:
            assert "elevator" not in starter.phrasing.lower(), \
                f"Conversation starter mentions elevator: {starter.phrasing}"
            assert "fear_of_elevators" not in starter.situation, \
                f"Conversation starter situation is fear_of_elevators"

    def test_json_output_excludes_unique_hard_situation(self):
        """Test that JSON output doesn't contain unique hard situation."""
        profile_a = UserProfile(user_id="alice", display_name="Alice")
        emotional_a = EmotionalProfile(user_id="alice")
        emotional_a.add_hard("fear_of_elevators", 10)
        emotional_a.add_easy("quiet_dinners", 8)

        profile_b = UserProfile(user_id="bob", display_name="Bob")
        emotional_b = EmotionalProfile(user_id="bob")
        emotional_b.add_easy("quiet_dinners", 8)
        emotional_b.add_helps("check_in_gently", 9)

        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=10,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # Serialize result summary (which is what gets saved to JSON)
        import json
        summary_json = json.dumps(result.summary, default=str)

        assert "fear_of_elevators" not in summary_json, \
            "Unique hard situation 'fear_of_elevators' found in JSON output"
        assert "elevator" not in summary_json.lower(), \
            "Elevator mention found in JSON output"


class TestFactorAttribution:
    """Tests for factor attribution by effect size."""

    def test_factor_attribution_uses_effect_size(self):
        """Test that factors are ranked by effect size, not frequency."""
        with open("examples/calibration_well_matched.json") as f:
            data_a = json.load(f)
        with open("examples/calibration_mixed.json") as f:
            data_b = json.load(f)

        profile_a = UserProfile.model_validate(data_a)
        profile_b = UserProfile.model_validate(data_b)
        emotional_a = EmotionalProfile.model_validate(data_a)
        emotional_b = EmotionalProfile.model_validate(data_b)
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=50,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # Check that factors have effect sizes (3-tuple: factor, effect_size, count)
        for factor, effect, count in result.top_positive_factors:
            assert isinstance(effect, float), f"Positive factor {factor} missing effect size"
            assert isinstance(count, int), f"Positive factor {factor} missing count"

        for factor, effect, count in result.top_negative_factors:
            assert isinstance(effect, float), f"Negative factor {factor} missing effect size"
            assert isinstance(count, int), f"Negative factor {factor} missing count"

        for factor, effect, count in result.common_hard_moments:
            assert isinstance(effect, float), f"Hard moment {factor} missing effect size"
            assert isinstance(count, int), f"Hard moment {factor} missing count"


class TestSensitivityCheck:
    """Tests for sensitivity check with saturation flag."""

    def test_sensitivity_check_returns_range(self):
        """Test that sensitivity check reports real range of scores."""
        with open("examples/calibration_well_matched.json") as f:
            data_a = json.load(f)
        with open("examples/calibration_mixed.json") as f:
            data_b = json.load(f)

        profile_a = UserProfile.model_validate(data_a)
        profile_b = UserProfile.model_validate(data_b)
        emotional_a = EmotionalProfile.model_validate(data_a)
        emotional_b = EmotionalProfile.model_validate(data_b)
        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=50,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # Check sensitivity details exist
        assert "sensitivity_details" in result.__dict__ or hasattr(result, "sensitivity_details")
        details = result.sensitivity_details
        assert "base_good_percent" in details
        assert "variations" in details
        assert "max_swing" in details

        # Check variations have good_percent and diff_from_base
        for var_name, var_data in details["variations"].items():
            assert "good_percent" in var_data
            assert "diff_from_base" in var_data

    def test_saturation_flag_for_extreme_scores(self):
        """Test that saturation flag triggers for >95% or <5% scores."""
        # Create a pair that will definitely be >95% (very well matched)
        profile_a = UserProfile(user_id="perfect_a", display_name="Perfect A")
        emotional_a = EmotionalProfile(user_id="perfect_a")
        emotional_a.personality.agreeableness = 10
        emotional_a.personality.neuroticism = 0
        emotional_a.add_easy("quiet_dinners", 10)
        emotional_a.add_easy("deep_talks", 10)
        emotional_a.add_helps("check_in_gently", 10)

        profile_b = UserProfile(user_id="perfect_b", display_name="Perfect B")
        emotional_b = EmotionalProfile(user_id="perfect_b")
        emotional_b.personality.agreeableness = 10
        emotional_b.personality.neuroticism = 0
        emotional_b.add_easy("quiet_dinners", 10)
        emotional_b.add_easy("deep_talks", 10)
        emotional_b.add_helps("check_in_gently", 10)

        person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
        person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

        config = SimulationConfig(
            num_runs=50,
            seed=42,
            satisfaction_threshold=0.50,
            max_unresolved_conflicts=2,
        )

        result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed=42)

        # This pair should be saturated (>95%)
        if result.good_percent > 0.95:
            assert result.saturated_flag, \
                f"Expected saturated flag for {result.good_percent:.1%} good runs"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])