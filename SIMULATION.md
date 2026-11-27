# Frequency Simulation Design & Calibration

## Overview

This document describes the 90-day relationship simulation architecture, calibration methodology, and parameter choices.

## Architecture

The simulation models two virtual persons over 90 days with:
- **Mood dynamics**: Mean-reverting Ornstein-Uhlenbeck process
- **Relationship state**: Liking, comfort, unresolved conflicts
- **Daily events**: Situations (easy/hard) triggered by day types
- **Partner responses**: Based on "what helps" preferences

### Mood Dynamics

```
m[t+1] = m[t] + θ(μ - m[t]) + σ·noise + event_push
```

Where:
- `μ` (mu): Long-term baseline from agreeableness
- `θ` (theta): Mean reversion speed from emotional stability
- `σ` (sigma): Noise volatility from emotional stability
- `event_push`: Situational events ±0.02 to ±0.2 per intensity point

**No built-in drift** — satisfaction/liking change ONLY from events, moods, shared tastes, and responses.

### Relationship Updates

Per interaction:
- **Liking**: `liking += interaction_quality × 0.1`
- **Comfort**: 
  - Hard situation, no help: `-0.05`
  - Hard situation, helped: `+0.02`
  - Neutral/good: `+0.01`

### Satisfaction Calculation

```
satisfaction = 0.4×norm(liking) + 0.4×norm(comfort) + 0.1×norm(mood) - 0.1×min(conflicts, 5)
```

Where `norm(x) = (x + 1) / 2` maps [-1, 1] → [0, 1].

## Calibration Set

Three contrasting demo pairs define the target operating range:

| Pair | Type | Target Good % | Rationale |
|------|------|---------------|-----------|
| Alex & Sam | Well-matched | 60-90% | High easy overlap, complementary helps, shared hobbies |
| Jordan & Casey | Mixed | 30-65% | Moderate overlap, some conflicting triggers |
| Riley & Morgan | Clashing | 5-30% | Low overlap, one's hard situations hit by other's habits |

### Well-Matched: Alex & Sam
- **Shared easy**: gaming_together, quiet_dinners, deep_talks, outdoor_walks
- **Complementary helps**: Alex needs space/check-ins, Sam needs reassurance/planning
- **Shared hobbies**: photography, gaming
- **Personalities**: Both stable, agreeable, secure attachment

### Mixed: Jordan & Casey
- **Moderate easy overlap**: cooking_together, watching_movies
- **Partial help overlap**: Jordan needs humor/distraction, Casey needs listening/presence
- **Some trigger conflict**: Jordan's hard (being_ignored) triggered by Casey's habit (need_space_first)
- **Personalities**: Moderate stability, one anxious attachment

### Clashing: Riley & Morgan
- **Minimal easy overlap**: only morning_coffee
- **Opposite triggers**: Riley's hard (sudden_changes) hit by Morgan's spontaneous habits
- **No help overlap**: Riley needs planning, Morgan avoids planning
- **Personalities**: Low stability, avoidant/conflict-escalating styles

## Good Run Thresholds

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| satisfaction_threshold | 0.45 | Slightly below neutral; allows mild dissatisfaction but not deep unhappiness |
| max_unresolved_conflicts | 2 | Stricter than before; 3 allowed too many "good" runs with lingering issues |
| require_both_want_continue | True | Both must independently want to continue |

These thresholds were chosen by:
1. Running 1000 simulations per calibration pair with old thresholds (50/3)
2. Observing score distributions
3. Adjusting until: clashing≈15%, mixed≈45%, well-matched≈75%
4. Verifying no pair hits exactly 0% or 100% (Wilson CI always has width)

## Factor Attribution: Effect Size, Not Frequency

For each situation/response, compute:
```
effect = mean(satisfaction_change | situation_occurred) - mean(satisfaction_change | situation_did_not_occur)
```

Rank by absolute effect size. This measures **impact**, not just how often something appeared.

## Sensitivity Check

Perturb key parameters by ±15%:
- Mood speed (θ)
- Noise (σ)  
- Event rate (day type weights)
- Thresholds (satisfaction_threshold, max_conflicts)

Run 50 simulations per variation. Report:
- Base good%
- Range across variations
- If base > 95% or < 5%: **"Saturated, not informative"** flag (not "stable")

## Privacy

Partner-facing reports:
- ✅ Shared interests (both have easy_situations for)
- ✅ Conversation starters (phrased generally: "How do you feel about X?")
- ❌ Individual hard situations (never named in other's report)
- ❌ Individual what-helps details (only shared/complementary)

Test: Profile with unique hard situation "fear_of_elevators" → assert string never appears in other's report or JSON output.

## Configuration

All thresholds in `SimulationConfig` (src/frequency/simulation/config.py):
- `satisfaction_threshold`
- `max_unresolved_conflicts` 
- `require_both_want_continue`
- Mood parameters
- Event push magnitudes
- Day generation weights
- Sensitivity parameters

## Running Calibration

```bash
frequency simulate-calibration --runs 200 --seed 42
```

Outputs side-by-side table:
| Metric | Well-Matched | Mixed | Clashing |
|--------|--------------|-------|----------|
| Good % | 75% | 45% | 15% |
| CI | [68%, 81%] | [38%, 52%] | [10%, 21%] |
| Saturation | No | No | No |
| Weekly trend | Plateau ~0.7 | Variable | Decline/flat |