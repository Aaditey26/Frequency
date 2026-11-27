"""
90-Day Relationship Simulation.

Simulates 90 days with a calendar of:
- Dates (weekly/biweekly based on social energy)
- Weekends
- Birthdays
- Busy work weeks
- Disagreements
- Stressful days

Daily interactions update mood, liking, comfort, and unresolved conflicts.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

from frequency.emotional import VirtualPerson
from frequency.models import UserProfile
from frequency.simulation.mood import (
    compute_event_push,
    compute_satisfaction,
    mood_step,
    update_relationship_state,
    MoodParams,
    wants_to_continue,
)


def deterministic_hash(s: str) -> int:
    """Deterministic hash for string (not affected by PYTHONHASHSEED)."""
    return int(hashlib.md5(s.encode()).hexdigest(), 16)


class DayType(Enum):
    """Types of days in the simulation."""

    NORMAL = "normal"
    DATE = "date"
    WEEKEND = "weekend"
    BIRTHDAY = "birthday"
    BUSY_WORK = "busy_work"
    DISAGREEMENT = "disagreement"
    STRESSFUL = "stressful"


@dataclass
class DayEvent:
    """A single day's event."""

    day: int  # 1-90
    day_type: DayType
    description: str
    # Effects
    situation: str | None = None  # situation triggered
    is_easy_a: bool | None = None  # easy for person A?
    is_easy_b: bool | None = None  # easy for person B?
    partner_response_a: str | None = None  # Response person A receives
    partner_response_b: str | None = None  # Response person B receives
    # Outcome
    interaction_quality: float = 0.0
    mood_push_a: float = 0.0
    mood_push_b: float = 0.0


@dataclass
class RelationshipResult:
    """Result of 90-day relationship simulation."""

    days: list[DayEvent]
    # Final state
    final_mood_a: float
    final_mood_b: float
    final_liking_a: float
    final_liking_b: float
    final_comfort_a: float
    final_comfort_b: float
    final_satisfaction_a: float
    final_satisfaction_b: float
    unresolved_conflicts_a: int
    unresolved_conflicts_b: int
    both_want_to_continue: bool
    # Weekly averages
    weekly_satisfaction_a: list[float]
    weekly_satisfaction_b: list[float]
    # Summary
    summary: str
    # Key factors
    top_positive_factors: list[str]
    top_negative_factors: list[str]
    common_hard_moments: list[str]


# Configuration for day generation
DAY_TYPE_WEIGHTS = {
    DayType.NORMAL: 0.50,
    DayType.DATE: 0.10,
    DayType.WEEKEND: 0.15,
    DayType.BIRTHDAY: 0.01,
    DayType.BUSY_WORK: 0.10,
    DayType.DISAGREEMENT: 0.08,
    DayType.STRESSFUL: 0.06,
}

# Situation mappings for day types
# Each entry: (situation_key, is_easy_by_default)
# The actual is_easy for each person is determined by their own profile
DAY_TYPE_SITUATIONS = {
    DayType.DATE: [
        "planned_dates",
        "deep_talks",
        "quiet_dinners",
        "outdoor_walks",
        "gaming_together",
        "cooking_together",
    ],
    DayType.WEEKEND: [
        "outdoor_walks",
        "gaming_together",
        "cooking_together",
        "watching_movies",
        "loud_crowds",       # Parties, bars - hard for some, easy for others
        "surprise_plans",    # Spontaneous activities
        "meeting_new_people", # Social events
        "unexpected_visitors", # Drop-ins
    ],
    DayType.BIRTHDAY: [
        "planned_dates",
        "deep_talks",
        "loud_crowds",       # Birthday parties
        "meeting_new_people", # Guests
    ],
    DayType.BUSY_WORK: [
        "sudden_schedule_changes",
        "long_phone_calls",
        "being_ignored",
        "being_criticized",  # Work feedback
    ],
    DayType.DISAGREEMENT: [
        "conflict_confrontation",
        "being_criticized",
        "surprise_plans",    # Last-minute changes during conflict
    ],
    DayType.STRESSFUL: [
        "sudden_schedule_changes",
        "being_criticized",
        "meeting_new_people",
        "loud_crowds",       # Overwhelming environments
        "unexpected_visitors", # Additional stress
    ],
}

# Base interaction quality by day type
DAY_TYPE_QUALITY = {
    DayType.NORMAL: 0.0,
    DayType.DATE: 0.15,
    DayType.WEEKEND: 0.10,
    DayType.BIRTHDAY: 0.20,
    DayType.BUSY_WORK: -0.10,
    DayType.DISAGREEMENT: -0.25,
    DayType.STRESSFUL: -0.15,
}


def generate_calendar(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    seed: int = 42,
) -> list[DayEvent]:
    """
    Generate 90-day calendar with weighted random day types.

    Date frequency influenced by social energy (meet_frequency).
    """
    random.seed(seed)

    # Average meet frequency from both people
    avg_meet_freq = (person_a.social_energy.meet_frequency + person_b.social_energy.meet_frequency) / 2
    # Scale date probability: 1-10 -> 0.05-0.20
    date_prob = 0.05 + (avg_meet_freq / 10.0) * 0.15

    days = []
    for day in range(1, 91):
        # Weekend every 7 days
        is_weekend = day % 7 in (0, 6)  # Days 6,7,13,14,...

        # Birthday (deterministic day for each person)
        birthday_a = (deterministic_hash(person_a.user_id) % 90) + 1
        birthday_b = (deterministic_hash(person_b.user_id) % 90) + 1
        is_birthday = day in (birthday_a, birthday_b)

        # Determine day type
        if is_birthday:
            day_type = DayType.BIRTHDAY
        elif is_weekend:
            # Weekends more likely to be dates or normal weekends
            r = random.random()
            if r < date_prob * 2:  # Higher date chance on weekends
                day_type = DayType.DATE
            else:
                day_type = DayType.WEEKEND
        else:
            # Weekday - weighted random
            r = random.random()
            cumulative = 0.0
            day_type = DayType.NORMAL
            for dt, weight in DAY_TYPE_WEIGHTS.items():
                if dt in (DayType.WEEKEND, DayType.BIRTHDAY):
                    continue
                # Adjust date probability
                if dt == DayType.DATE:
                    weight = date_prob
                cumulative += weight
                if r < cumulative:
                    day_type = dt
                    break

        # Get situation for this day type
        situation = None
        if day_type in DAY_TYPE_SITUATIONS:
            situation = random.choice(DAY_TYPE_SITUATIONS[day_type])

        # Determine if situation is easy/hard for EACH person based on their profile
        is_easy_a = False
        is_easy_b = False
        if situation:
            # A person finds it easy if they have it in easy_situations with rating >= 6
            # Hard if they have it in hard_situations with rating >= 6
            # Default: neutral (not explicitly easy or hard)
            easy_rating_a = person_a.easy_situations.get(situation, 0)
            hard_rating_a = person_a.hard_situations.get(situation, 0)
            easy_rating_b = person_b.easy_situations.get(situation, 0)
            hard_rating_b = person_b.hard_situations.get(situation, 0)

            # Easy if explicitly rated easy (>=6) and not rated hard
            is_easy_a = easy_rating_a >= 6 and hard_rating_a < 6
            is_easy_b = easy_rating_b >= 6 and hard_rating_b < 6

        # Partner responses (if hard situation for that person) - separate for each person
        partner_response_a = None  # Response person A receives from person B
        partner_response_b = None  # Response person B receives from person A
        if situation:
            # Person B responds to person A's hard situation using person B's what-helps
            if not is_easy_a and person_b.what_helps:
                partner_response_a = max(person_b.what_helps, key=person_b.what_helps.get)
            # Person A responds to person B's hard situation using person A's what-helps
            if not is_easy_b and person_a.what_helps:
                partner_response_b = max(person_a.what_helps, key=person_a.what_helps.get)

        days.append(DayEvent(
            day=day,
            day_type=day_type,
            description=day_type.value.replace("_", " ").title(),
            situation=situation,
            is_easy_a=is_easy_a,
            is_easy_b=is_easy_b,
            partner_response_a=partner_response_a,
            partner_response_b=partner_response_b,
        ))

    return days


def simulate_relationship(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    calendar: list[DayEvent] | None = None,
    seed: int = 42,
    config: SimulationConfig | None = None,
) -> RelationshipResult:
    """
    Simulate 90-day relationship.

    Args:
        person_a: First person
        person_b: Second person
        profile_a: Taste profile for person A
        profile_b: Taste profile for person B
        calendar: Pre-generated calendar (generates if None)
        seed: Random seed for reproducibility

    Returns:
        RelationshipResult with full simulation details
    """
    if seed is not None:
        random.seed(seed)

    if calendar is None:
        calendar = generate_calendar(person_a, person_b, seed=seed)

    # Taste similarity
    from frequency import compute_compatibility
    taste_similarity = compute_compatibility(profile_a, profile_b).overall_score / 100.0

    # Mood parameters
    params_a = MoodParams.from_personality(
        person_a.personality.emotional_stability(),
        person_a.personality.agreeableness / 10.0,
    )
    params_b = MoodParams.from_personality(
        person_b.personality.emotional_stability(),
        person_b.personality.agreeableness / 10.0,
    )

    # Simulation copies
    sim_a = VirtualPerson(
        user_id=person_a.user_id,
        display_name=person_a.display_name,
        personality=person_a.personality,
        social_energy=person_a.social_energy,
        easy_situations=dict(person_a.easy_situations),
        hard_situations=dict(person_a.hard_situations),
        what_helps=dict(person_a.what_helps),
        taste_profile_id=person_a.taste_profile_id,
        mood=person_a.mood,
        mood_mu=params_a.mu,
        mood_theta=params_a.theta,
        mood_sigma=params_a.sigma,
        liking=person_a.liking,
        comfort=person_a.comfort,
        unresolved_conflicts=person_a.unresolved_conflicts,
    )
    sim_b = VirtualPerson(
        user_id=person_b.user_id,
        display_name=person_b.display_name,
        personality=person_b.personality,
        social_energy=person_b.social_energy,
        easy_situations=dict(person_b.easy_situations),
        hard_situations=dict(person_b.hard_situations),
        what_helps=dict(person_b.what_helps),
        taste_profile_id=person_b.taste_profile_id,
        mood=person_b.mood,
        mood_mu=params_b.mu,
        mood_theta=params_b.theta,
        mood_sigma=params_b.sigma,
        liking=person_b.liking,
        comfort=person_b.comfort,
        unresolved_conflicts=person_b.unresolved_conflicts,
    )

    # Track weekly satisfaction
    weekly_sat_a = []
    weekly_sat_b = []
    week_sat_sum_a = 0.0
    week_sat_sum_b = 0.0
    week_days = 0

    # Track factors
    positive_factors: dict[str, int] = {}
    negative_factors: dict[str, int] = {}
    hard_moments: dict[str, int] = {}

    for day_event in calendar:
        # Interaction quality depends on person's actual experience (easy/hard situations)
        # Base day type quality is just a modifier; actual quality comes from situations
        base_day_quality = DAY_TYPE_QUALITY[day_event.day_type]

        # Situation effects
        mood_push_a = 0.0
        mood_push_b = 0.0
        was_hard_a = False
        was_hard_b = False
        partner_helped_a = False
        partner_helped_b = False

        # Compute interaction quality for each person based on their experience
        interaction_quality_a = base_day_quality
        interaction_quality_b = base_day_quality

        if day_event.situation and day_event.is_easy_a is not None and day_event.is_easy_b is not None:
            # Person A's experience
            if day_event.is_easy_a:
                mood_push_a += compute_event_push(sim_a, day_event.situation, is_easy=True, config=config)
                positive_factors[day_event.situation] = positive_factors.get(day_event.situation, 0) + 1
                interaction_quality_a += 0.1  # Easy situation boost
            else:
                was_hard_a = True
                partner_helped_a = day_event.partner_response_a is not None
                mood_push_a += compute_event_push(
                    sim_a, day_event.situation, is_easy=False, partner_response=day_event.partner_response_a, config=config
                )
                negative_factors[day_event.situation] = negative_factors.get(day_event.situation, 0) + 1
                hard_moments[day_event.situation] = hard_moments.get(day_event.situation, 0) + 1
                interaction_quality_a -= 0.15  # Hard situation penalty
                if not partner_helped_a:
                    sim_a.unresolved_conflicts += 1

            # Person B's experience
            if day_event.is_easy_b:
                mood_push_b += compute_event_push(sim_b, day_event.situation, is_easy=True, config=config)
                positive_factors[day_event.situation] = positive_factors.get(day_event.situation, 0) + 1
                interaction_quality_b += 0.1
            else:
                was_hard_b = True
                partner_helped_b = day_event.partner_response_b is not None
                mood_push_b += compute_event_push(
                    sim_b, day_event.situation, is_easy=False, partner_response=day_event.partner_response_b, config=config
                )
                negative_factors[day_event.situation] = negative_factors.get(day_event.situation, 0) + 1
                hard_moments[day_event.situation] = hard_moments.get(day_event.situation, 0) + 1
                interaction_quality_b -= 0.15
                if not partner_helped_b:
                    sim_b.unresolved_conflicts += 1

        # Update moods
        sim_a.mood = mood_step(sim_a.mood, params_a, event_push=mood_push_a)
        sim_b.mood = mood_step(sim_b.mood, params_b, event_push=mood_push_b)

        # Update relationship state (separate for each person)
        update_relationship_state(sim_a, interaction_quality_a, was_hard_a, partner_helped_a)
        update_relationship_state(sim_b, interaction_quality_b, was_hard_b, partner_helped_b)

        # Record in day event (use average for display)
        day_event.interaction_quality = (interaction_quality_a + interaction_quality_b) / 2
        day_event.mood_push_a = mood_push_a
        day_event.mood_push_b = mood_push_b

        # Weekly tracking
        week_sat_sum_a += compute_satisfaction(sim_a)
        week_sat_sum_b += compute_satisfaction(sim_b)
        week_days += 1

        if week_days == 7:
            weekly_sat_a.append(week_sat_sum_a / 7)
            weekly_sat_b.append(week_sat_sum_b / 7)
            week_sat_sum_a = 0.0
            week_sat_sum_b = 0.0
            week_days = 0

    # Final satisfaction
    final_sat_a = compute_satisfaction(sim_a)
    final_sat_b = compute_satisfaction(sim_b)

    # Both want to continue
    both_continue = (
        final_sat_a > 0.3
        and final_sat_b > 0.3
        and sim_a.liking > -0.3
        and sim_b.liking > -0.3
    )

    # Top factors
    top_positive = sorted(positive_factors.items(), key=lambda x: -x[1])[:3]
    top_negative = sorted(negative_factors.items(), key=lambda x: -x[1])[:3]
    common_hard = sorted(hard_moments.items(), key=lambda x: -x[1])[:3]

    # Generate summary
    summary = generate_relationship_summary(
        sim_a, sim_b, calendar, final_sat_a, final_sat_b, both_continue,
        top_positive, top_negative, common_hard
    )

    return RelationshipResult(
        days=calendar,
        final_mood_a=sim_a.mood,
        final_mood_b=sim_b.mood,
        final_liking_a=sim_a.liking,
        final_liking_b=sim_b.liking,
        final_comfort_a=sim_a.comfort,
        final_comfort_b=sim_b.comfort,
        final_satisfaction_a=final_sat_a,
        final_satisfaction_b=final_sat_b,
        unresolved_conflicts_a=sim_a.unresolved_conflicts,
        unresolved_conflicts_b=sim_b.unresolved_conflicts,
        both_want_to_continue=both_continue,
        weekly_satisfaction_a=weekly_sat_a,
        weekly_satisfaction_b=weekly_sat_b,
        summary=summary,
        top_positive_factors=[f[0] for f in top_positive],
        top_negative_factors=[f[0] for f in top_negative],
        common_hard_moments=[f[0] for f in common_hard],
    )


def generate_relationship_summary(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    days: list[DayEvent],
    sat_a: float,
    sat_b: float,
    both_continue: bool,
    top_positive: list[tuple[str, int]],
    top_negative: list[tuple[str, int]],
    common_hard: list[tuple[str, int]],
) -> str:
    """Generate human-readable summary."""
    lines = [
        f"90-Day Relationship: {person_a.display_name or person_a.user_id} × {person_b.display_name or person_b.user_id}",
        "",
        f"Final Satisfaction: {sat_a:.2f} / {sat_b:.2f}",
        f"Final Liking: {person_a.liking:.2f} / {person_b.liking:.2f}",
        f"Final Comfort: {person_a.comfort:.2f} / {person_b.comfort:.2f}",
        f"Unresolved Conflicts: {person_a.unresolved_conflicts} / {person_b.unresolved_conflicts}",
        f"Both Want to Continue: {'Yes' if both_continue else 'No'}",
        "",
        "Weekly Satisfaction (Person A):",
    ]
    for i, s in enumerate(person_a.weekly_satisfaction if hasattr(person_a, 'weekly_satisfaction') else [], 1):
        lines.append(f"  Week {i}: {s:.2f}")

    if top_positive:
        lines.append("\nWhat Helped Most:")
        for factor, count in top_positive:
            lines.append(f"  • {factor}: {count} times")

    if top_negative:
        lines.append("\nWhat Hurt Most:")
        for factor, count in top_negative:
            lines.append(f"  • {factor}: {count} times")

    if common_hard:
        lines.append("\nMost Common Hard Moments:")
        for factor, count in common_hard:
            lines.append(f"  • {factor}: {count} times")

    lines.append(f"\nTotal days simulated: {len(days)}")

    return "\n".join(lines)


def run_multiple_simulations(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    num_runs: int = 200,
    base_seed: int = 42,
) -> list[RelationshipResult]:
    """
    Run multiple relationship simulations with different seeds.

    Uses same seeds for every pair for reproducibility.
    """
    results = []
    for i in range(num_runs):
        # Generate new calendar for each run
        calendar = generate_calendar(person_a, person_b, seed=base_seed + i * 1000)
        result = simulate_relationship(
            person_a, person_b, profile_a, profile_b,
            calendar=calendar,
            seed=base_seed + i * 1000,
        )
        results.append(result)
    return results