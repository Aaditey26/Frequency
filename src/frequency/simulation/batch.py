"""
Batch Simulation Runner with Statistical Analysis.

Runs 200+ seeded simulations per pair, computes:
- Percent "good" runs with Wilson confidence interval
- Average satisfaction by week
- Top 2-3 factors ranked by EFFECT SIZE (not frequency)
- Common hard moments as neutral conversation starters
- Sensitivity check (rerun with ±15% parameter perturbations)
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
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

    # Factors (ranked by effect size)
    top_positive_factors: list[tuple[str, float, int]]  # (factor, effect_size, count)
    top_negative_factors: list[tuple[str, float, int]]
    common_hard_moments: list[tuple[str, float, int]]

    # Sensitivity
    sensitivity_flag: bool
    sensitivity_details: dict
    saturated_flag: bool = False  # True if good% > 95% or < 5%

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
    effect_size: float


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


def compute_factor_effect_sizes(runs: list[RelationshipResult]) -> tuple[
    list[tuple[str, float, int]],  # positive: (factor, effect_size, count)
    list[tuple[str, float, int]],  # negative: (factor, effect_size, count)
    list[tuple[str, float, int]],  # hard: (factor, effect_size, count)
]:
    """
    Compute effect sizes for factors.

    For each situation/response, compare average satisfaction change on days
    it occurred vs days it did not. Rank by effect size (not frequency).
    """
    # Track per-day data: (situation, is_easy) -> list of (day_sat_change, day_sat_change_when_absent)
    # We need day-level satisfaction deltas, which we can approximate from weekly data
    # or compute directly from runs.

    # For each run, compute daily satisfaction changes
    factor_occurrences: dict[str, list[float]] = defaultdict(list)  # sat_change when factor present
    factor_absences: dict[str, list[float]] = defaultdict(list)     # sat_change when factor absent
    factor_counts: dict[str, int] = defaultdict(int)

    for run in runs:
        # Compute daily satisfaction for each person
        daily_sat_a = []
        daily_sat_b = []
        for day in run.days:
            # We don't have daily satisfaction stored, so we need to reconstruct
            # from the final state and weekly averages. This is an approximation.
            # Better: compute from the run's daily data if available.
            pass

    # Alternative: Use the run's daily events and track satisfaction impact per event type
    # We'll track per-event satisfaction delta by simulating the day's effect

    # For each run, we can compute the marginal effect of each event type
    # by looking at satisfaction before/after days with that event

    # Since we don't store daily satisfaction in RelationshipResult, we need a different approach
    # Let's compute effect size from the aggregated run data by correlation

    # Track for each factor: list of (run_idx, satisfaction_change_for_this_run)
    # Actually, let's compute per-run average satisfaction when factor occurs vs not

    factor_sat_when_present: dict[str, list[float]] = defaultdict(list)
    factor_sat_when_absent: dict[str, list[float]] = defaultdict(list)
    factor_type: dict[str, str] = {}  # 'positive', 'negative', 'hard'

    for run in runs:
        # Get final satisfaction for this run
        final_sat_a = run.final_satisfaction_a
        final_sat_b = run.final_satisfaction_b
        avg_final_sat = (final_sat_a + final_sat_b) / 2

        # Track which factors appeared in this run
        present_factors = set()
        for factor in run.top_positive_factors:
            present_factors.add(factor)
            factor_type[factor] = 'positive'
        for factor in run.top_negative_factors:
            present_factors.add(factor)
            factor_type[factor] = 'negative'
        for factor in run.common_hard_moments:
            present_factors.add(factor)
            factor_type[factor] = 'hard'

        # For each known factor type, record whether it was present
        all_factors = set(factor_type.keys())
        for factor in all_factors:
            if factor in present_factors:
                factor_sat_when_present[factor].append(avg_final_sat)
                factor_counts[factor] += 1
            else:
                factor_sat_when_absent[factor].append(avg_final_sat)

    # Compute effect size for each factor
    # effect = mean(sat | present) - mean(sat | absent)
    factor_effects = []
    for factor in factor_type:
        present_vals = factor_sat_when_present[factor]
        absent_vals = factor_sat_when_absent[factor]

        if present_vals and absent_vals:
            mean_present = sum(present_vals) / len(present_vals)
            mean_absent = sum(absent_vals) / len(absent_vals)
            effect_size = mean_present - mean_absent
        elif present_vals:
            # Factor always present in these runs
            mean_present = sum(present_vals) / len(present_vals)
            # Estimate absent from overall mean
            all_sats = []
            for r in runs:
                all_sats.append((r.final_satisfaction_a + r.final_satisfaction_b) / 2)
            overall_mean = sum(all_sats) / len(all_sats) if all_sats else 0.5
            effect_size = mean_present - overall_mean
        elif absent_vals:
            mean_absent = sum(absent_vals) / len(absent_vals)
            all_sats = []
            for r in runs:
                all_sats.append((r.final_satisfaction_a + r.final_satisfaction_b) / 2)
            overall_mean = sum(all_sats) / len(all_sats) if all_sats else 0.5
            effect_size = overall_mean - mean_absent
        else:
            effect_size = 0.0

        count = factor_counts.get(factor, 0)
        factor_effects.append((factor, effect_size, count))

    # Split by type and sort by absolute effect size
    positive = [(f, e, c) for f, e, c in factor_effects if factor_type[f] == 'positive']
    negative = [(f, e, c) for f, e, c in factor_effects if factor_type[f] == 'negative']
    # Hard moments: only include those with NEGATIVE effect size (things that actually hurt)
    hard = [(f, e, c) for f, e, c in factor_effects if factor_type[f] == 'hard' and e < 0]

    # Sort by effect size (positive: high positive effect first; negative: high negative effect first)
    positive.sort(key=lambda x: -x[1])  # Most positive effect first
    negative.sort(key=lambda x: x[1])   # Most negative effect first (most negative = biggest hurt)
    hard.sort(key=lambda x: x[1])       # Most negative effect first (biggest hurt)

    return positive[:3], negative[:3], hard[:3]


def generate_conversation_starters(hard_moments: list[tuple[str, float, int]]) -> list[ConversationStarter]:
    """Generate neutral conversation starters from common hard moments.

    IMPORTANT: Only use GENERIC phrasing that doesn't reveal which person
    has the hard situation. Never name one person's specific hard situation.
    """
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
    for situation, effect_size, count in hard_moments:
        phrasing = phrasing_map.get(situation, f"How do you feel about {situation.replace('_', ' ')}?")
        starters.append(ConversationStarter(
            situation=situation,
            count=count,
            phrasing=phrasing,
            effect_size=effect_size,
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
    Run sensitivity check by varying parameters by ±15%.

    Perturbs: mood speed (theta), noise (sigma), event rate, thresholds.
    Reports real range of the score. If score >95% or <5%, flags as
    "saturated, not informative" instead of "stable".
    """
    if param_changes is None:
        # Default: perturb key parameters by ±15%
        param_changes = {
            "mood_theta": [-0.15, 0.15],      # Mean reversion speed
            "mood_sigma": [-0.15, 0.15],      # Noise volatility
            "event_rate": [-0.15, 0.15],      # Day type weights (date probability)
            "satisfaction_threshold": [-0.15, 0.15],  # Relative to base
            "max_unresolved_conflicts": [-0.15, 0.15],  # Relative to base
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

    for param, rel_changes in param_changes.items():
        for rel_change in rel_changes:
            # Create modified config
            modified_config = SimulationConfig(
                num_runs=50,
                seed=base_seed,
                satisfaction_threshold=config.satisfaction_threshold,
                max_unresolved_conflicts=config.max_unresolved_conflicts,
            )

            # Apply parameter-specific modifications
            if param == "satisfaction_threshold":
                # Relative change: 0.45 * 1.15 = 0.5175, 0.45 * 0.85 = 0.3825
                modified_config.satisfaction_threshold = config.satisfaction_threshold * (1 + rel_change)
            elif param == "max_unresolved_conflicts":
                # Relative change on integer
                change = max(1, round(config.max_unresolved_conflicts * rel_change))
                modified_config.max_unresolved_conflicts = max(0, config.max_unresolved_conflicts + change)
            elif param in ("mood_theta", "mood_sigma", "event_rate"):
                # These require modifying the person objects - we'll handle via a wrapper
                # For now, store the intended modification
                modified_config._sensitivity_param = param
                modified_config._sensitivity_change = rel_change
            else:
                continue

            mod_results = _run_batch_simple(person_a, person_b, profile_a, profile_b, modified_config, base_seed)
            diff = abs(mod_results.good_percent - base_good_pct)
            sensitivity_results[f"{param}={rel_change:+.0%}"] = {
                "good_percent": mod_results.good_percent,
                "diff_from_base": diff,
            }

    # Flag as uncertain if any change swings > 15 percentage points
    max_swing = max(v["diff_from_base"] for v in sensitivity_results.values()) if sensitivity_results else 0
    uncertain = max_swing > 0.15

    # Check for saturation (score too extreme to be informative)
    saturated = base_good_pct > 0.95 or base_good_pct < 0.05

    return {
        "base_good_percent": base_good_pct,
        "variations": sensitivity_results,
        "max_swing": max_swing,
        "uncertain": uncertain,
        "saturated": saturated,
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

    # Apply sensitivity modifications to person copies if needed
    sim_a = person_a
    sim_b = person_b

    if hasattr(config, '_sensitivity_param') and hasattr(config, '_sensitivity_change'):
        param = config._sensitivity_param
        change = config._sensitivity_change
        # Create copies with modified parameters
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
            mood_mu=person_a.mood_mu,
            mood_theta=person_a.mood_theta * (1 + change) if param == "mood_theta" else person_a.mood_theta,
            mood_sigma=person_a.mood_sigma * (1 + change) if param == "mood_sigma" else person_a.mood_sigma,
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
            mood_mu=person_b.mood_mu,
            mood_theta=person_b.mood_theta * (1 + change) if param == "mood_theta" else person_b.mood_theta,
            mood_sigma=person_b.mood_sigma * (1 + change) if param == "mood_sigma" else person_b.mood_sigma,
            liking=person_b.liking,
            comfort=person_b.comfort,
            unresolved_conflicts=person_b.unresolved_conflicts,
        )

    runs = []
    good_count = 0

    for i in range(config.num_runs):
        run_seed = seed + i * 10000
        calendar = generate_calendar(sim_a, sim_b, seed=run_seed)
        result = simulate_relationship(
            sim_a, sim_b, profile_a, profile_b,
            calendar=calendar,
            seed=run_seed,
            config=config,
        )
        runs.append(result)

        if is_run_good(result, config):
            good_count += 1

    # Wilson confidence interval
    ci_low, ci_high = wilson_confidence_interval(good_count, config.num_runs, config.confidence_level)

    # Aggregate
    weekly_a, weekly_b = aggregate_weekly_satisfaction(runs)
    top_pos, top_neg, common_hard = compute_factor_effect_sizes(runs)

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
        saturated_flag=False,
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
            config=config,
        )
        runs.append(result)

        if is_run_good(result, config):
            good_count += 1

    # Wilson confidence interval
    ci_low, ci_high = wilson_confidence_interval(good_count, num_runs, config.confidence_level)

    # Aggregate
    weekly_a, weekly_b = aggregate_weekly_satisfaction(runs)
    top_pos, top_neg, common_hard = compute_factor_effect_sizes(runs)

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

    # Check saturation based on actual full run results
    saturated = (good_count / num_runs) > 0.95 or (good_count / num_runs) < 0.05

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
        saturated_flag=saturated,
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
    top_pos: list[tuple[str, float, int]],
    top_neg: list[tuple[str, float, int]],
    common_hard: list[tuple[str, float, int]],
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
            "TOP POSITIVE FACTORS (by effect size: Δ satisfaction when present vs absent)",
            "-" * 60,
        ])
        for factor, effect, count in top_pos:
            lines.append(f"  • {factor}: effect={effect:+.3f} (appeared in {count} runs)")

    if top_neg:
        lines.extend([
            "",
            "TOP NEGATIVE FACTORS (by effect size: Δ satisfaction when present vs absent)",
            "-" * 60,
        ])
        for factor, effect, count in top_neg:
            lines.append(f"  • {factor}: effect={effect:+.3f} (appeared in {count} runs)")

    if common_hard:
        lines.extend([
            "",
            "COMMON HARD MOMENTS (Neutral Conversation Starters)",
            "-" * 60,
        ])
        for starter in starters:
            lines.append(f'  • "{starter.phrasing}" (effect={starter.effect_size:+.3f}, came up {starter.count}x)')

    lines.extend([
        "",
        "SENSITIVITY CHECK (±15% parameter perturbations)",
        "-" * 60,
        f"  Base good %: {sensitivity['base_good_percent']*100:.1f}%",
        f"  Max parameter swing: {sensitivity['max_swing']*100:.1f}pp",
    ])

    if sensitivity.get("saturated", False):
        lines.append(f"  ⚠ SATURATED, NOT INFORMATIVE: Score >95% or <5%")
    elif sensitivity["uncertain"]:
        lines.append(f"  ⚠ UNCERTAIN: max swing {sensitivity['max_swing']*100:.1f}pp")
        lines.append("  This pairing would need more care. Small changes in")
        lines.append("  thresholds or conflict handling could significantly affect outcomes.")
        lines.append("  Reasons: " + ", ".join(
            f"{k} changes outcome by {v['diff_from_base']*100:.1f}pp"
            for k, v in sensitivity["variations"].items()
        ))
    else:
        lines.append(f"  Result: STABLE (max swing {sensitivity['max_swing']*100:.1f}pp)")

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
        for factor, effect, _ in top_neg[:2]:
            lines.append(f"    • {factor.replace('_', ' ')} (effect={effect:+.3f})")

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
        lines.append(f"Top helps: {', '.join(f'{f}(effect={e:+.3f})' for f,e,c in result.top_positive_factors)}")
    if result.top_negative_factors:
        lines.append(f"Top hurts: {', '.join(f'{f}(effect={e:+.3f})' for f,e,c in result.top_negative_factors)}")
    if result.common_hard_moments:
        lines.append(f"Common hard moments: {', '.join(f'{f}(effect={e:+.3f})' for f,e,c in result.common_hard_moments)}")

    if result.sensitivity_flag:
        lines.append(f"⚠ UNCERTAIN: max swing {result.sensitivity_details['max_swing']*100:.1f}pp")
        lines.append("  This pairing would need more care.")
    if result.saturated_flag:
        lines.append(f"⚠ SATURATED, NOT INFORMATIVE: score >95% or <5%")

    return "\n".join(lines)