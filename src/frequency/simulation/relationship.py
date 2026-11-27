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
    situation: str | None = None  # easy/hard situation triggered
    is_easy: bool | None = None
    partner_response: str | None = None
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
DAY_TYPE_SITUATIONS = {
    DayType.DATE: [
        ("planned_dates", True),
        ("deep_talks", True),
        ("quiet_dinners", True),
        ("outdoor_walks", True),
        ("gaming_together", True),
    ],
    DayType.WEEKEND: [
        ("outdoor_walks", True),
        ("gaming_together", True),
        ("cooking_together", True),
        ("watching_movies", True),
    ],
    DayType.BIRTHDAY: [
        ("planned_dates", True),
        ("deep_talks", True),
    ],
    DayType.BUSY_WORK: [
        ("sudden_schedule_changes", False),
        ("long_phone_calls", False),
        ("being_ignored", False),
    ],
    DayType.DISAGREEMENT: [
        ("conflict_confrontation", False),
        ("being_criticized", False),
    ],
    DayType.STRESSFUL: [
        ("sudden_schedule_changes", False),
        ("being_criticized", False),
        ("meeting_new_people", False),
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

        # Birthday (random day for each person)
        birthday_a = (person_a.user_id.__hash__() % 90) + 1
        birthday_b = (person_b.user_id.__hash__() % 90) + 1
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
        is_easy = None
        if day_type in DAY_TYPE_SITUATIONS:
            situation, is_easy = random.choice(DAY_TYPE_SITUATIONS[day_type])

        # Partner response (if hard situation)
        partner_response = None
        if situation and not is_easy:
            # Each person responds with their top what-helps for the other
            if person_a.what_helps:
                partner_response = max(person_a.what_helps, key=person_a.what_helps.get)

        days.append(DayEvent(
            day=day,
            day_type=day_type,
            description=day_type.value.replace("_", " ").title(),
            situation=situation,
            is_easy=is_easy,
            partner_response=partner_response,
        ))

    return days


def simulate_relationship(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    calendar: list[DayEvent] | None = None,
    seed: int = 42,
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
        # Base quality from day type + taste similarity
        base_quality = DAY_TYPE_QUALITY[day_event.day_type]
        quality_boost = taste_similarity * 0.1  # Shared interests help
        interaction_quality = base_quality + quality_boost

        # Situation effects
        mood_push_a = 0.0
        mood_push_b = 0.0
        was_hard = False
        partner_helped = False

        if day_event.situation and day_event.is_easy is not None:
            if day_event.is_easy:
                # Easy situation
                mood_push_a += compute_event_push(sim_a, day_event.situation, is_easy=True)
                mood_push_b += compute_event_push(sim_b, day_event.situation, is_easy=True)
                positive_factors[day_event.situation] = positive_factors.get(day_event.situation, 0) + 1
            else:
                # Hard situation
                was_hard = True
                partner_helped = day_event.partner_response is not None
                mood_push_a += compute_event_push(
                    sim_a, day_event.situation, is_easy=False, partner_response=day_event.partner_response
                )
                mood_push_b += compute_event_push(
                    sim_b, day_event.situation, is_easy=False, partner_response=day_event.partner_response
                )
                negative_factors[day_event.situation] = negative_factors.get(day_event.situation, 0) + 1
                hard_moments[day_event.situation] = hard_moments.get(day_event.situation, 0) + 1

                # Track conflict
                if not partner_helped:
                    sim_a.unresolved_conflicts += 1
                    sim_b.unresolved_conflicts += 1

        # Update moods
        sim_a.mood = mood_step(sim_a.mood, params_a, event_push=mood_push_a)
        sim_b.mood = mood_step(sim_b.mood, params_b, event_push=mood_push_b)

        # Update relationship state
        update_relationship_state(sim_a, interaction_quality, was_hard, partner_helped)
        update_relationship_state(sim_b, interaction_quality, was_hard, partner_helped)

        # Record in day event
        day_event.interaction_quality = interaction_quality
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