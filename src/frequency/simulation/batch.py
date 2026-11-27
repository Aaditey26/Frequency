"""
Batch Simulation Runner with Statistical Analysis.

Runs 200+ seeded simulations per pair, computes:
- Percent "good" runs with Wilson confidence interval
- Average satisfaction by week
- Top 2-3 factors that helped/hurt
- Common hard moments as neutral conversation starters
- Sensitivity check (rerun with small parameter changes)
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Literal

from frequency.emotional import VirtualPerson
from frequency.models import UserProfile
from frequency.simulation.relationship import (
    RelationshipResult,
    generate_calendar,
    simulate_relationship,
)
from frequency.simulation.config import SimulationConfig


@dataclass
class BatchResult:
    """Results of batch simulation."""

    # Overall
    total_runs: int
    good_runs: int
    good_percent: float
    wilson_ci_low: float
    wilson_ci_high: float

    # Weekly satisfaction averages
    weekly_satisfaction_a: list[float]
    weekly_satisfaction_b: list[float]

    # Factors
    top_positive_factors: list[tuple[str, int]]  # (factor, count)
    top_negative_factors: list[tuple[str, int]]
    common_hard_moments: list[tuple[str, int]]

    # Sensitivity
    sensitivity_flag: bool
    sensitivity_details: dict

    # Individual runs (for debugging)
    runs: list[RelationshipResult] = field(default_factory=list)

    # Summary
    summary: str = ""


@dataclass
class ConversationStarter:
    """A neutral conversation starter derived from common hard moments."""

    situation: str
    count: int
    phrasing: str


def wilson_confidence_interval(successes: int, trials: int, confidence: float = 0.95) -> tuple[float, float]:
    """
    Wilson score interval for binomial proportion.

    Args:
        successes: Number of successes
        trials: Total trials
        confidence: Confidence level (default 0.95)

    Returns:
        (lower_bound, upper_bound) as proportions (0-1)
    """
    if trials == 0:
        return (0.0, 1.0)

    z = 1.96  # 95% confidence
    if confidence == 0.99:
        z = 2.576
    elif confidence == 0.90:
        z = 1.645

    p = successes / trials
    denominator = 1 + z**2 / trials
    centre = (p + z**2 / (2 * trials)) / denominator
    half_width = (z * math.sqrt(p * (1 - p) / trials + z**2 / (4 * trials**2))) / denominator

    lower = max(0.0, centre - half_width)
    upper = min(1.0, centre + half_width)

    return (lower, upper)


def is_run_good(result: RelationshipResult, config: SimulationConfig) -> bool:
    """
    Determine if a run is "good" based on config thresholds.

    Good = both satisfaction above threshold, unresolved conflicts below limit, both want to continue.
    """
    return (
        result.final_satisfaction_a >= config.satisfaction_threshold
        and result.final_satisfaction_b >= config.satisfaction_threshold
        and result.unresolved_conflicts_a <= config.max_unresolved_conflicts
        and result.unresolved_conflicts_b <= config.max_unresolved_conflicts
        and result.both_want_to_continue
    )


def aggregate_weekly_satisfaction(runs: list[RelationshipResult]) -> tuple[list[float], list[float]]:
    """Aggregate weekly satisfaction across runs."""
    max_weeks = max(len(r.weekly_satisfaction_a) for r in runs) if runs else 0
    weekly_a = []
    weekly_b = []

    for week in range(max_weeks):
        vals_a = [r.weekly_satisfaction_a[week] for r in runs if week < len(r.weekly_satisfaction_a)]
        vals_b = [r.weekly_satisfaction_b[week] for r in runs if week < len(r.weekly_satisfaction_b)]
        weekly_a.append(sum(vals_a) / len(vals_a) if vals_a else 0.0)
        weekly_b.append(sum(vals_b) / len(vals_b) if vals_b else 0.0)

    return weekly_a, weekly_b


def aggregate_factors(runs: list[RelationshipResult]) -> tuple[list[tuple[str, int]], list[tuple[str, int]], list[tuple[str, int]]]:
    """Aggregate positive/negative factors and hard moments across runs."""
    from collections import Counter

    positive = Counter()
    negative = Counter()
    hard = Counter()

    for r in runs:
        for factor in r.top_positive_factors:
            positive[factor] += 1
        for factor in r.top_negative_factors:
            negative[factor] += 1
        for factor in r.common_hard_moments:
            hard[factor] += 1

    return (
        positive.most_common(3),
        negative.most_common(3),
        hard.most_common(3),
    )


def generate_conversation_starters(hard_moments: list[tuple[str, int]]) -> list[ConversationStarter]:
    """Generate neutral conversation starters from common hard moments."""
    phrasing_map = {
        "loud_crowds": "How do you feel about crowded places?",
        "long_phone_calls": "What's your take on long phone calls?",
        "surprise_plans": "Do you like surprise plans or prefer knowing ahead?",
        "meeting_new_people": "How do you feel meeting new people?",
        "being_criticized": "How do you handle criticism?",
        "sudden_schedule_changes": "How do you deal with last-minute changes?",
        "unexpected_visitors": "What do you think about unexpected visitors?",
        "public_speaking": "How do you feel about public speaking?",
        "conflict_confrontation": "How do you prefer to handle disagreements?",
        "being_ignored": "How do you feel when messages go unanswered?",
    }

    starters = []
    for situation, count in hard_moments:
        phrasing = phrasing_map.get(situation, f"How do you feel about {situation.replace('_', ' ')}?")
        starters.append(ConversationStarter(
            situation=situation,
            count=count,
            phrasing=phrasing,
        ))
    return starters


def run_sensitivity_check(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    config: SimulationConfig,
    base_seed: int,
    param_changes: dict | None = None,
) -> dict:
    """
    Run sensitivity check by varying parameters slightly.

    Runs a smaller batch directly (without recursive sensitivity check).
    """
    if param_changes is None:
        param_changes = {
            "satisfaction_threshold": [config.satisfaction_threshold - 0.05, config.satisfaction_threshold + 0.05],
            "max_unresolved_conflicts": [config.max_unresolved_conflicts - 1, config.max_unresolved_conflicts + 1],
        }

    # Run base with fewer runs, no sensitivity check
    base_config = SimulationConfig(
        num_runs=50,
        seed=base_seed,
        satisfaction_threshold=config.satisfaction_threshold,
        max_unresolved_conflicts=config.max_unresolved_conflicts,
    )
    base_results = _run_batch_simple(person_a, person_b, profile_a, profile_b, base_config, base_seed)
    base_good_pct = base_results.good_percent

    sensitivity_results = {}

    for param, values in param_changes.items():
        for val in values:
            # Create modified config
            modified_config = SimulationConfig(
                num_runs=50,
                seed=base_seed,
                satisfaction_threshold=val if param == "satisfaction_threshold" else config.satisfaction_threshold,
                max_unresolved_conflicts=val if param == "max_unresolved_conflicts" else config.max_unresolved_conflicts,
            )
            mod_results = _run_batch_simple(person_a, person_b, profile_a, profile_b, modified_config, base_seed)
            diff = abs(mod_results.good_percent - base_good_pct)
            sensitivity_results[f"{param}={val}"] = {
                "good_percent": mod_results.good_percent,
                "diff_from_base": diff,
            }

    # Flag as uncertain if any change swings > 15 percentage points
    max_swing = max(v["diff_from_base"] for v in sensitivity_results.values()) if sensitivity_results else 0
    uncertain = max_swing > 0.15

    return {
        "base_good_percent": base_good_pct,
        "variations": sensitivity_results,
        "max_swing": max_swing,
        "uncertain": uncertain,
    }


def _run_batch_simple(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    config: SimulationConfig,
    seed: int,
) -> BatchResult:
    """
    Run batch simulation without sensitivity check (for internal use).
    """
    import random
    random.seed(seed)

    runs = []
    good_count = 0

    for i in range(config.num_runs):
        run_seed = seed + i * 10000
        calendar = generate_calendar(person_a, person_b, seed=run_seed)
        result = simulate_relationship(
            person_a, person_b, profile_a, profile_b,
            calendar=calendar,
            seed=run_seed,
        )
        runs.append(result)

        if is_run_good(result, config):
            good_count += 1

    # Wilson confidence interval
    ci_low, ci_high = wilson_confidence_interval(good_count, config.num_runs, config.confidence_level)

    # Aggregate
    weekly_a, weekly_b = aggregate_weekly_satisfaction(runs)
    top_pos, top_neg, common_hard = aggregate_factors(runs)

    # Minimal result without sensitivity
    return BatchResult(
        total_runs=config.num_runs,
        good_runs=good_count,
        good_percent=good_count / config.num_runs,
        wilson_ci_low=ci_low,
        wilson_ci_high=ci_high,
        weekly_satisfaction_a=weekly_a,
        weekly_satisfaction_b=weekly_b,
        top_positive_factors=top_pos,
        top_negative_factors=top_neg,
        common_hard_moments=common_hard,
        sensitivity_flag=False,
        sensitivity_details={},
        runs=runs,
        summary="",
    )


def run_batch_simulation(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    config: SimulationConfig,
    seed: int = 42,
    num_runs: int | None = None,
) -> BatchResult:
    """
    Run batch simulation with statistical analysis.

    Args:
        person_a: First person
        person_b: Second person
        profile_a: Taste profile for person A
        profile_b: Taste profile for person B
        config: Simulation configuration
        seed: Base random seed
        num_runs: Number of runs (uses config.num_runs if None)

    Returns:
        BatchResult with full analysis
    """
    if num_runs is None:
        num_runs = config.num_runs

    random.seed(seed)

    # Run simulations
    runs = []
    good_count = 0

    for i in range(num_runs):
        run_seed = seed + i * 10000
        calendar = generate_calendar(person_a, person_b, seed=run_seed)
        result = simulate_relationship(
            person_a, person_b, profile_a, profile_b,
            calendar=calendar,
            seed=run_seed,
        )
        runs.append(result)

        if is_run_good(result, config):
            good_count += 1

    # Wilson confidence interval
    ci_low, ci_high = wilson_confidence_interval(good_count, num_runs, config.confidence_level)

    # Aggregate
    weekly_a, weekly_b = aggregate_weekly_satisfaction(runs)
    top_pos, top_neg, common_hard = aggregate_factors(runs)

    # Sensitivity check
    sensitivity = run_sensitivity_check(person_a, person_b, profile_a, profile_b, config, seed)

    # Conversation starters
    starters = generate_conversation_starters(common_hard)

    # Generate summary
    summary = generate_batch_summary(
        num_runs, good_count, ci_low, ci_high,
        weekly_a, weekly_b,
        top_pos, top_neg, common_hard,
        sensitivity,
        starters,
    )

    return BatchResult(
        total_runs=num_runs,
        good_runs=good_count,
        good_percent=good_count / num_runs,
        wilson_ci_low=ci_low,
        wilson_ci_high=ci_high,
        weekly_satisfaction_a=weekly_a,
        weekly_satisfaction_b=weekly_b,
        top_positive_factors=top_pos,
        top_negative_factors=top_neg,
        common_hard_moments=common_hard,
        sensitivity_flag=sensitivity["uncertain"],
        sensitivity_details=sensitivity,
        runs=runs,
        summary=summary,
    )


def generate_batch_summary(
    total_runs: int,
    good_runs: int,
    ci_low: float,
    ci_high: float,
    weekly_a: list[float],
    weekly_b: list[float],
    top_pos: list[tuple[str, int]],
    top_neg: list[tuple[str, int]],
    common_hard: list[tuple[str, int]],
    sensitivity: dict,
    starters: list[ConversationStarter],
) -> str:
    """Generate human-readable batch summary."""
    good_pct = good_runs / total_runs * 100

    lines = [
        "=" * 60,
        "BATCH SIMULATION RESULTS",
        "=" * 60,
        f"Total Runs: {total_runs}",
        f"Good Runs: {good_runs} ({good_pct:.1f}%)",
        f"Wilson 95% CI: [{ci_low*100:.1f}%, {ci_high*100:.1f}%]",
        "",
        "WEEKLY SATISFACTION (Average)",
        "-" * 60,
    ]

    for i, (a, b) in enumerate(zip(weekly_a, weekly_b), 1):
        lines.append(f"  Week {i:2d}: Person A={a:.2f}, Person B={b:.2f}")

    if top_pos:
        lines.extend([
            "",
            "TOP POSITIVE FACTORS",
            "-" * 60,
        ])
        for factor, count in top_pos:
            lines.append(f"  • {factor}: appeared in {count} runs")

    if top_neg:
        lines.extend([
            "",
            "TOP NEGATIVE FACTORS",
            "-" * 60,
        ])
        for factor, count in top_neg:
            lines.append(f"  • {factor}: appeared in {count} runs")

    if common_hard:
        lines.extend([
            "",
            "COMMON HARD MOMENTS (Neutral Conversation Starters)",
            "-" * 60,
        ])
        for starter in starters:
            lines.append(f"  • \"{starter.phrasing}\" (came up {starter.count}x)")

    lines.extend([
        "",
        "SENSITIVITY CHECK",
        "-" * 60,
        f"  Base good %: {sensitivity['base_good_percent']*100:.1f}%",
        f"  Max parameter swing: {sensitivity['max_swing']*100:.1f}pp",
        f"  Result uncertain: {'YES - would need more care' if sensitivity['uncertain'] else 'NO - stable'}",
    ])

    if sensitivity["uncertain"]:
        lines.append("")
        lines.append("  NOTE: This pairing would need more care. Small changes in")
        lines.append("  thresholds or conflict handling could significantly affect outcomes.")
        lines.append("  Reasons: " + ", ".join(
            f"{k} changes outcome by {v['diff_from_base']*100:.1f}pp"
            for k, v in sensitivity["variations"].items()
        ))

    lines.extend([
        "",
        "INTERPRETATION",
        "-" * 60,
    ])

    if good_pct >= 70:
        lines.append("  This pairing shows strong compatibility. Most simulations")
        lines.append("  result in a satisfying relationship with mutual interest.")
    elif good_pct >= 40:
        lines.append("  This pairing has moderate compatibility. Many simulations")
        lines.append("  work out well, but some challenges appear consistently.")
    else:
        lines.append("  This pairing would need more care. Few simulations")
        lines.append("  reach the 'good' threshold. Consistent challenges include:")
        for factor, _ in top_neg[:2]:
            lines.append(f"    • {factor.replace('_', ' ')}")

    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)


def format_batch_result_for_cli(result: BatchResult) -> str:
    """Format batch result for CLI output (concise)."""
    good_pct = result.good_percent * 100
    ci_low = result.wilson_ci_low * 100
    ci_high = result.wilson_ci_high * 100

    lines = [
        f"Batch Simulation: {result.total_runs} runs",
        f"Good: {result.good_runs} ({good_pct:.1f}%) [95% CI: {ci_low:.1f}%-{ci_high:.1f}%]",
        f"Weekly Satisfaction (A): {[f'{x:.2f}' for x in result.weekly_satisfaction_a[:4]]}...",
        f"Weekly Satisfaction (B): {[f'{x:.2f}' for x in result.weekly_satisfaction_b[:4]]}...",
    ]

    if result.top_positive_factors:
        lines.append(f"Top helps: {', '.join(f'{f}({c})' for f,c in result.top_positive_factors)}")
    if result.top_negative_factors:
        lines.append(f"Top hurts: {', '.join(f'{f}({c})' for f,c in result.top_negative_factors)}")
    if result.common_hard_moments:
        lines.append(f"Common hard moments: {', '.join(f'{f}({c})' for f,c in result.common_hard_moments)}")

    if result.sensitivity_flag:
        lines.append(f"⚠ UNCERTAIN: max swing {result.sensitivity_details['max_swing']*100:.1f}pp")
        lines.append("  This pairing would need more care.")

    return "\n".join(lines)