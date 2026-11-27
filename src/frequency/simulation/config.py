"""
Simulation Configuration.

All thresholds and parameters for the relationship simulation in one place.
Documented with defaults and rationale.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class SimulationConfig:
    """
    Configuration for relationship simulation.

    All parameters are in one place for easy tuning and documentation.

    Attributes:
        # Run configuration
        num_runs: Number of simulations per pair (default 200)
        seed: Base random seed for reproducibility (default 42)
        confidence_level: Wilson CI confidence level (default 0.95)

        # "Good run" thresholds
        satisfaction_threshold: Minimum final satisfaction (0-1) for "good" run (default 0.5)
        max_unresolved_conflicts: Maximum unresolved conflicts for "good" run (default 3)
        require_both_want_continue: Both must want to continue (default True)

        # Mood dynamics
        base_mood_mu: Base long-term mood baseline (default 0.0)
        base_mood_theta: Base mean reversion speed (default 0.1)
        base_mood_sigma: Base noise volatility (default 0.15)

        # Relationship updates
        liking_update_rate: How fast liking changes per interaction (default 0.1)
        comfort_update_rate: How fast comfort changes per interaction (default 0.05)
        comfort_hard_penalty: Comfort drop on unhelped hard situation (default 0.05)
        comfort_help_bonus: Comfort gain when helped (default 0.02)
        comfort_neutral_gain: Comfort gain on neutral/good interaction (default 0.01)

        # Event push magnitudes
        easy_push_per_intensity: Mood push per intensity point for easy situations (default 0.02)
        hard_push_per_intensity: Mood push per intensity point for hard situations (default -0.02)
        helps_reduction_max: Max reduction of hard push from what-helps (default 0.8)

        # Day generation
        base_date_probability: Base probability of a date day (default 0.10)
        meet_freq_scale: How much meet_frequency scales date probability (default 0.15)
        weekend_date_multiplier: Date probability multiplier on weekends (default 2.0)

        # Day type weights (must sum to ~1.0 excluding weekend/birthday)
        day_type_weights: Weights for weekday day types

        # Base interaction quality by day type
        day_type_quality: Base interaction quality for each day type

        # Situation triggers by day type
        situation_triggers: Possible (situation, is_easy) pairs for each day type

        # Sensitivity check
        sensitivity_params: Parameters to vary for sensitivity check
        sensitivity_swing_threshold: Max swing (percentage points) before flagging uncertain (default 15)
    """

    # Run configuration
    num_runs: int = 200
    seed: int = 42
    confidence_level: float = 0.95

    # "Good run" thresholds
    satisfaction_threshold: float = 0.50
    max_unresolved_conflicts: int = 2
    require_both_want_continue: bool = True

    # Mood dynamics (base values, modified by personality)
    base_mood_mu: float = 0.0
    base_mood_theta: float = 0.1
    base_mood_sigma: float = 0.15

    # Relationship updates
    liking_update_rate: float = 0.1
    comfort_update_rate: float = 0.05
    comfort_hard_penalty: float = 0.05
    comfort_help_bonus: float = 0.02
    comfort_neutral_gain: float = 0.01

    # Event push magnitudes
    easy_push_per_intensity: float = 0.01
    hard_push_per_intensity: float = -0.03
    helps_reduction_max: float = 0.8

    # Day generation
    base_date_probability: float = 0.10
    meet_freq_scale: float = 0.15
    weekend_date_multiplier: float = 2.0

    # Day type weights (for weekdays only)
    day_type_weights: dict[str, float] = field(default_factory=lambda: {
        "normal": 0.50,
        "date": 0.10,
        "busy_work": 0.10,
        "disagreement": 0.08,
        "stressful": 0.06,
    })

    # Base interaction quality by day type
    day_type_quality: dict[str, float] = field(default_factory=lambda: {
        "normal": 0.0,
        "date": 0.15,
        "weekend": 0.10,
        "birthday": 0.20,
        "busy_work": -0.10,
        "disagreement": -0.25,
        "stressful": -0.15,
    })

    # Situation triggers by day type
    situation_triggers: dict[str, list[tuple[str, bool]]] = field(default_factory=lambda: {
        "date": [
            ("planned_dates", True),
            ("deep_talks", True),
            ("quiet_dinners", True),
            ("outdoor_walks", True),
            ("gaming_together", True),
        ],
        "weekend": [
            ("outdoor_walks", True),
            ("gaming_together", True),
            ("cooking_together", True),
            ("watching_movies", True),
        ],
        "birthday": [
            ("planned_dates", True),
            ("deep_talks", True),
        ],
        "busy_work": [
            ("sudden_schedule_changes", False),
            ("long_phone_calls", False),
            ("being_ignored", False),
        ],
        "disagreement": [
            ("conflict_confrontation", False),
            ("being_criticized", False),
        ],
        "stressful": [
            ("sudden_schedule_changes", False),
            ("being_criticized", False),
            ("meeting_new_people", False),
        ],
    })

    # Sensitivity check
    sensitivity_params: dict[str, list[float]] = field(default_factory=lambda: {
        "satisfaction_threshold": [-0.05, 0.05],  # Relative to base
        "max_unresolved_conflicts": [-1, 1],  # Relative to base
    })
    sensitivity_swing_threshold: float = 15.0  # Percentage points

    def __post_init__(self):
        """Validate configuration."""
        if self.num_runs < 1:
            raise ValueError("num_runs must be >= 1")
        if not 0 <= self.satisfaction_threshold <= 1:
            raise ValueError("satisfaction_threshold must be in [0, 1]")
        if self.max_unresolved_conflicts < 0:
            raise ValueError("max_unresolved_conflicts must be >= 0")
        if not 0 < self.confidence_level < 1:
            raise ValueError("confidence_level must be in (0, 1)")


# Default configuration instance
DEFAULT_SIMULATION_CONFIG = SimulationConfig()


def create_config(**overrides) -> SimulationConfig:
    """Create a SimulationConfig with optional overrides."""
    return SimulationConfig(**overrides)