"""
First Date Simulation.

Simulates a first date with several moments:
- Choosing a venue
- Conversation
- A small awkward moment
- The ending

Shared tastes raise enjoyment; clashing preferences or triggered hard situations lower it.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Literal

from frequency.emotional import VirtualPerson
from frequency.models import UserProfile
from frequency.simulation.mood import (
    compute_event_push,
    compute_satisfaction,
    mood_step,
    update_relationship_state,
    MoodParams,
)


@dataclass
class DateMoment:
    """A single moment in the date."""

    name: str
    description: str
    # What happens in this moment
    shared_interest_boost: float = 0.0  # From taste similarity
    hard_situation: str | None = None  # Triggered hard situation (if any)
    easy_situation: str | None = None  # Triggered easy situation (if any)
    partner_response: str | None = None  # Partner's response to hard situation
    # Outcome
    interaction_quality: float = 0.0  # -1 to 1
    mood_push_a: float = 0.0
    mood_push_b: float = 0.0


@dataclass
class DateResult:
    """Result of a first date simulation."""

    moments: list[DateMoment]
    final_mood_a: float
    final_mood_b: float
    final_liking_a: float
    final_liking_b: float
    final_comfort_a: float
    final_comfort_b: float
    satisfaction_a: float
    satisfaction_b: float
    both_want_second_date: bool
    summary: str


# Predefined date moments
DEFAULT_DATE_MOMENTS = [
    DateMoment(
        name="venue_choice",
        description="Choosing where to go",
        shared_interest_boost=0.1,
        easy_situation="planned_dates",
    ),
    DateMoment(
        name="conversation",
        description="Getting to know each other",
        shared_interest_boost=0.15,
        easy_situation="deep_talks",
    ),
    DateMoment(
        name="awkward_moment",
        description="A small awkward moment (silence, spill, etc.)",
        shared_interest_boost=0.0,
        hard_situation="being_criticized",  # Could be self-criticism or perceived judgment
    ),
    DateMoment(
        name="ending",
        description="Saying goodbye",
        shared_interest_boost=0.05,
        easy_situation="quiet_dinners",  # If dinner date
    ),
]


def compute_taste_similarity(profile_a: UserProfile, profile_b: UserProfile) -> float:
    """
    Compute taste similarity between two profiles (0-1).
    Reuses the existing compatibility engine's scoring.
    """
    from frequency import compute_compatibility

    report = compute_compatibility(profile_a, profile_b)
    return report.overall_score / 100.0


def simulate_first_date(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    moments: list[DateMoment] | None = None,
    seed: int | None = None,
) -> DateResult:
    """
    Simulate a first date between two virtual persons.

    Args:
        person_a: First person
        person_b: Second person
        profile_a: Taste profile for person A
        profile_b: Taste profile for person B
        moments: Custom date moments (uses defaults if None)
        seed: Random seed for reproducibility

    Returns:
        DateResult with full simulation details
    """
    if seed is not None:
        random.seed(seed)

    if moments is None:
        moments = DEFAULT_DATE_MOMENTS

    # Compute taste similarity once
    taste_similarity = compute_taste_similarity(profile_a, profile_b)

    # Mood parameters for each person
    params_a = MoodParams.from_personality(
        person_a.personality.emotional_stability(),
        person_a.personality.agreeableness / 10.0,
    )
    params_b = MoodParams.from_personality(
        person_b.personality.emotional_stability(),
        person_b.personality.agreeableness / 10.0,
    )

    # Track moods and relationship state
    mood_a = person_a.mood
    mood_b = person_b.mood

    # Make copies for simulation so originals aren't modified
    sim_person_a = VirtualPerson(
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
    sim_person_b = VirtualPerson(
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

    result_moments = []

    for moment in moments:
        # Base interaction quality from taste similarity
        base_quality = (taste_similarity - 0.5) * 0.4  # -0.2 to 0.2

        # Shared interest boost
        shared_boost = moment.shared_interest_boost * taste_similarity

        # Easy situation boost
        easy_boost = 0.0
        if moment.easy_situation:
            # Both get boost if they both find it easy
            intensity_a = sim_person_a.easy_situations.get(moment.easy_situation, 5)
            intensity_b = sim_person_b.easy_situations.get(moment.easy_situation, 5)
            easy_boost = (intensity_a + intensity_b) / 20.0 * 0.1  # 0 to 0.1

        # Hard situation penalty
        hard_penalty = 0.0
        partner_response_a = None
        partner_response_b = None

        if moment.hard_situation:
            # Check if either person finds this hard
            intensity_a = sim_person_a.hard_situations.get(moment.hard_situation, 5)
            intensity_b = sim_person_b.hard_situations.get(moment.hard_situation, 5)

            # Penalty based on max intensity
            max_intensity = max(intensity_a, intensity_b)
            hard_penalty = -max_intensity / 10.0 * 0.3  # -0.03 to -0.3

            # Partner responses (simulate: each responds with their top what-helps)
            if sim_person_a.what_helps:
                partner_response_b = max(sim_person_a.what_helps, key=sim_person_a.what_helps.get)
            if sim_person_b.what_helps:
                partner_response_a = max(sim_person_b.what_helps, key=sim_person_b.what_helps.get)

        # Total interaction quality for this moment
        interaction_quality = base_quality + shared_boost + easy_boost + hard_penalty
        interaction_quality = max(-1.0, min(1.0, interaction_quality))

        # Mood pushes
        mood_push_a = 0.0
        mood_push_b = 0.0

        if moment.easy_situation:
            mood_push_a += compute_event_push(sim_person_a, moment.easy_situation, is_easy=True)
            mood_push_b += compute_event_push(sim_person_b, moment.easy_situation, is_easy=True)

        if moment.hard_situation:
            mood_push_a += compute_event_push(
                sim_person_a, moment.hard_situation, is_easy=False, partner_response=partner_response_a
            )
            mood_push_b += compute_event_push(
                sim_person_b, moment.hard_situation, is_easy=False, partner_response=partner_response_b
            )

        # Update moods
        sim_person_a.mood = mood_step(sim_person_a.mood, params_a, event_push=mood_push_a)
        sim_person_b.mood = mood_step(sim_person_b.mood, params_b, event_push=mood_push_b)

        # Update relationship state
        update_relationship_state(sim_person_a, interaction_quality, moment.hard_situation is not None, partner_response_a is not None)
        update_relationship_state(sim_person_b, interaction_quality, moment.hard_situation is not None, partner_response_b is not None)

        # Record moment
        result_moment = DateMoment(
            name=moment.name,
            description=moment.description,
            shared_interest_boost=moment.shared_interest_boost,
            hard_situation=moment.hard_situation,
            easy_situation=moment.easy_situation,
            partner_response=partner_response_a or partner_response_b,
            interaction_quality=interaction_quality,
            mood_push_a=mood_push_a,
            mood_push_b=mood_push_b,
        )
        result_moments.append(result_moment)

    # Final satisfaction
    satisfaction_a = compute_satisfaction(sim_person_a)
    satisfaction_b = compute_satisfaction(sim_person_b)

    # Both want second date?
    both_want_second = (
        satisfaction_a > 0.3
        and satisfaction_b > 0.3
        and sim_person_a.liking > -0.3
        and sim_person_b.liking > -0.3
    )

    # Generate summary
    summary = generate_date_summary(
        sim_person_a, sim_person_b, result_moments, satisfaction_a, satisfaction_b, both_want_second
    )

    return DateResult(
        moments=result_moments,
        final_mood_a=sim_person_a.mood,
        final_mood_b=sim_person_b.mood,
        final_liking_a=sim_person_a.liking,
        final_liking_b=sim_person_b.liking,
        final_comfort_a=sim_person_a.comfort,
        final_comfort_b=sim_person_b.comfort,
        satisfaction_a=satisfaction_a,
        satisfaction_b=satisfaction_b,
        both_want_second_date=both_want_second,
        summary=summary,
    )


def generate_date_summary(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    moments: list[DateMoment],
    sat_a: float,
    sat_b: float,
    both_want: bool,
) -> str:
    """Generate a human-readable summary of the date."""
    lines = [
        f"First Date: {person_a.display_name or person_a.user_id} × {person_b.display_name or person_b.user_id}",
        "",
        "Moments:",
    ]

    for m in moments:
        quality_desc = "positive" if m.interaction_quality > 0 else "neutral" if m.interaction_quality == 0 else "negative"
        lines.append(f"  • {m.description}: {quality_desc} (quality: {m.interaction_quality:.2f})")
        if m.hard_situation:
            lines.append(f"    Hard situation triggered: {m.hard_situation}")
            if m.partner_response:
                lines.append(f"    Partner responded with: {m.partner_response}")
        if m.easy_situation:
            lines.append(f"    Easy situation enjoyed: {m.easy_situation}")

    lines.extend([
        "",
        f"Final mood: {person_a.display_name or 'A'}={person_a.mood:.2f}, {person_b.display_name or 'B'}={person_b.mood:.2f}",
        f"Liking: {person_a.liking:.2f} / {person_b.liking:.2f}",
        f"Comfort: {person_a.comfort:.2f} / {person_b.comfort:.2f}",
        f"Satisfaction: {sat_a:.2f} / {sat_b:.2f}",
        "",
        "Both want a second date: " + ("Yes" if both_want else "No"),
    ])

    return "\n".join(lines)


def simulate_multiple_dates(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    num_dates: int = 3,
    base_seed: int = 42,
) -> list[DateResult]:
    """
    Simulate multiple dates (e.g., first 3 dates) with increasing familiarity.

    Each date gets a small familiarity bonus to interaction quality.
    """
    results = []
    for i in range(num_dates):
        # Modify moments slightly for variety
        moments = [DateMoment(
            name=m.name,
            description=m.description,
            shared_interest_boost=m.shared_interest_boost + i * 0.02,  # Familiarity bonus
            hard_situation=m.hard_situation,
            easy_situation=m.easy_situation,
            partner_response=m.partner_response,
        ) for m in DEFAULT_DATE_MOMENTS]

        result = simulate_first_date(
            person_a, person_b, profile_a, profile_b,
            moments=moments,
            seed=base_seed + i,
        )
        results.append(result)

    return results