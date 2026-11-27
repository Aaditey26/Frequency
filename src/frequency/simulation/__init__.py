"""
Simulation Module for Frequency.

Provides virtual human modeling, first date simulation, 90-day relationship
simulation, and batch statistical analysis.
"""

from .config import SimulationConfig, DEFAULT_SIMULATION_CONFIG, create_config
from .mood import (
    MoodParams,
    mood_step,
    simulate_mood_trajectory,
    compute_event_push,
    update_relationship_state,
    compute_satisfaction,
    wants_to_continue,
)
from .date import (
    DateMoment,
    DateResult,
    DEFAULT_DATE_MOMENTS,
    simulate_first_date,
    simulate_multiple_dates,
)
from .relationship import (
    DayType,
    DayEvent,
    RelationshipResult,
    generate_calendar,
    simulate_relationship,
    run_multiple_simulations,
)
from .batch import (
    BatchResult,
    ConversationStarter,
    wilson_confidence_interval,
    is_run_good,
    aggregate_weekly_satisfaction,
    aggregate_factors,
    generate_conversation_starters,
    run_sensitivity_check,
    run_batch_simulation,
    format_batch_result_for_cli,
)

__all__ = [
    # Config
    "SimulationConfig",
    "DEFAULT_SIMULATION_CONFIG",
    "create_config",
    # Mood
    "MoodParams",
    "mood_step",
    "simulate_mood_trajectory",
    "compute_event_push",
    "update_relationship_state",
    "compute_satisfaction",
    "wants_to_continue",
    # Date
    "DateMoment",
    "DateResult",
    "DEFAULT_DATE_MOMENTS",
    "simulate_first_date",
    "simulate_multiple_dates",
    # Relationship
    "DayType",
    "DayEvent",
    "RelationshipResult",
    "generate_calendar",
    "simulate_relationship",
    "run_multiple_simulations",
    # Batch
    "BatchResult",
    "ConversationStarter",
    "wilson_confidence_interval",
    "is_run_good",
    "aggregate_weekly_satisfaction",
    "aggregate_factors",
    "generate_conversation_starters",
    "run_sensitivity_check",
    "run_batch_simulation",
    "format_batch_result_for_cli",
]