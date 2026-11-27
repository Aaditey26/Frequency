"""
Mood Dynamics for Virtual Persons.

Implements mean-reverting mood process (Ornstein-Uhlenbeck):
m[t+1] = m[t] + theta*(mu - m[t]) + sigma*noise + event_push

Where:
- mu: long-term baseline (from agreeableness)
- theta: speed of mean reversion (from emotional stability)
- sigma: noise volatility (from emotional stability)
- event_push: situational events (easy/hard situations, partner responses)
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Literal

from frequency.emotional import VirtualPerson


@dataclass
class MoodParams:
    """Parameters for mood dynamics derived from personality."""

    mu: float  # Long-term baseline (-1 to 1)
    theta: float  # Mean reversion speed (0 to 1)
    sigma: float  # Noise volatility (0 to 1)

    @classmethod
    def from_personality(cls, emotional_stability: float, agreeableness: float) -> "MoodParams":
        """
        Create mood parameters from personality traits.

        Args:
            emotional_stability: 0-1 scale (1 = very stable, 0 = very reactive)
            agreeableness: 0-1 scale (1 = very agreeable)

        Returns:
            MoodParams with derived values
        """
        # Low emotional stability = larger sigma (more volatile), slower recovery (lower theta)
        # High emotional stability = smaller sigma, faster recovery
        sigma = 0.1 + (1.0 - emotional_stability) * 0.3  # 0.1 to 0.4
        theta = 0.05 + emotional_stability * 0.2  # 0.05 to 0.25

        # Agreeableness shifts baseline: more agreeable = slightly positive baseline
        mu = (agreeableness - 0.5) * 0.3  # -0.15 to 0.15

        return cls(mu=mu, theta=theta, sigma=sigma)


def mood_step(
    current_mood: float,
    params: MoodParams,
    event_push: float = 0.0,
    noise: float | None = None,
) -> float:
    """
    Single step of mood dynamics.

    m[t+1] = m[t] + theta*(mu - m[t]) + sigma*noise + event_push

    Args:
        current_mood: Current mood value (-1 to 1)
        params: Mood parameters
        event_push: External event influence (-1 to 1)
        noise: Random noise (default: standard normal)

    Returns:
        New mood value, clamped to [-1, 1]
    """
    if noise is None:
        noise = random.gauss(0, 1)

    # Mean-reverting Ornstein-Uhlenbeck step
    new_mood = (
        current_mood
        + params.theta * (params.mu - current_mood)
        + params.sigma * noise
        + event_push
    )

    # Clamp to [-1, 1]
    return max(-1.0, min(1.0, new_mood))


def simulate_mood_trajectory(
    initial_mood: float,
    params: MoodParams,
    steps: int,
    event_pushes: list[float] | None = None,
    seed: int | None = None,
) -> list[float]:
    """
    Simulate mood trajectory over multiple steps.

    Args:
        initial_mood: Starting mood
        params: Mood parameters
        steps: Number of steps to simulate
        event_pushes: Optional list of event pushes per step
        seed: Random seed for reproducibility

    Returns:
        List of mood values (length = steps + 1, including initial)
    """
    if seed is not None:
        random.seed(seed)

    mood = initial_mood
    trajectory = [mood]

    for i in range(steps):
        push = event_pushes[i] if event_pushes and i < len(event_pushes) else 0.0
        mood = mood_step(mood, params, event_push=push)
        trajectory.append(mood)

    return trajectory


def compute_event_push(
    person: VirtualPerson,
    situation: str,
    is_easy: bool,
    partner_response: str | None = None,
    config: "SimulationConfig | None" = None,
) -> float:
    """
    Compute mood push from a situation.

    Easy situations: positive push proportional to intensity
    Hard situations: negative push proportional to intensity
    Partner's helpful response: reduces negative push

    Args:
        person: VirtualPerson experiencing the event
        situation: Situation key
        is_easy: Whether this is an easy (True) or hard (False) situation
        partner_response: Partner's response action key (optional)
        config: Optional SimulationConfig for push magnitudes

    Returns:
        Event push value (typically -0.2 to 0.2)
    """
    from frequency.simulation.config import DEFAULT_SIMULATION_CONFIG
    cfg = config or DEFAULT_SIMULATION_CONFIG

    if is_easy:
        intensity = person.easy_situations.get(situation, 5)
        # Positive push: 0.015 to 0.15 based on intensity 1-10
        base_push = intensity * cfg.easy_push_per_intensity
    else:
        intensity = person.hard_situations.get(situation, 5)
        # Negative push: -0.025 to -0.25 based on intensity 1-10
        base_push = intensity * cfg.hard_push_per_intensity

        # Check if partner response matches what helps
        if partner_response and partner_response in person.what_helps:
            helps_rating = person.what_helps[partner_response]
            # Reduce negative push by up to helps_reduction_max based on how much it helps (1-10)
            reduction = helps_rating / 10.0 * cfg.helps_reduction_max
            base_push = base_push * (1.0 - reduction)

    return base_push


def update_relationship_state(
    person: VirtualPerson,
    interaction_quality: float,
    was_hard: bool,
    partner_helped: bool,
) -> None:
    """
    Update liking and comfort after an interaction.

    Args:
        person: VirtualPerson to update
        interaction_quality: -1 to 1 (negative = bad, positive = good)
        was_hard: Whether a hard situation was triggered
        partner_helped: Whether partner responded with what helps
    """
    # Liking updates from interaction quality
    person.liking += interaction_quality * 0.1
    person.liking = max(-1.0, min(1.0, person.liking))

    # Comfort changes ONLY from events - no built-in drift
    # Hard situation without help: comfort drops
    # Hard situation with help: small comfort gain from being supported
    # Easy situation: comfort increases slightly
    # Neutral (no situation): no change
    if was_hard and not partner_helped:
        person.comfort -= 0.05
    elif was_hard and partner_helped:
        person.comfort += 0.02  # Comfort gain from being supported
    elif interaction_quality > 0:
        person.comfort += 0.005  # Easy situations only (reduced from 0.01)
    # If interaction_quality <= 0 and no hard situation: no comfort change

    person.comfort = max(-1.0, min(1.0, person.comfort))


def compute_satisfaction(person: VirtualPerson) -> float:
    """
    Compute overall relationship satisfaction (0-1 scale).

    Combines: liking, comfort, mood, inverse conflicts
    """
    # Base from liking, comfort, mood (weighted)
    base = (person.liking + 1) / 2 * 0.4 + (person.comfort + 1) / 2 * 0.4 + (person.mood + 1) / 2 * 0.1

    # Conflict penalty
    conflict_penalty = min(0.15 * person.unresolved_conflicts, 0.6)

    return max(0.0, min(1.0, base - conflict_penalty))


def wants_to_continue(person: VirtualPerson, threshold: float = 0.3) -> bool:
    """
    Check if person wants to continue the relationship.

    Args:
        person: VirtualPerson to check
        threshold: Minimum satisfaction threshold (default 0.3)

    Returns:
        True if they want to continue
    """
    return compute_satisfaction(person) > threshold and person.liking > -0.3