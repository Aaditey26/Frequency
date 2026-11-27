# Frequency Simulation Documentation

Complete technical specification for the virtual human simulation, first date simulation, 90-day relationship simulation, and batch statistical analysis.

---

## Table of Contents

1. [Overview](#overview)
2. [Mood Dynamics (Ornstein-Uhlenbeck Process)](#mood-dynamics-ornstein-uhlenbeck-process)
3. [Virtual Person Parameters](#virtual-person-parameters)
4. [Event Push Computation](#event-push-computation)
5. [Relationship State Updates](#relationship-state-updates)
6. [Satisfaction & Continuation](#satisfaction--continuation)
7. [First Date Simulation](#first-date-simulation)
8. [90-Day Relationship Simulation](#90-day-relationship-simulation)
9. [Calendar Generation](#calendar-generation)
10. [Batch Simulation & Statistics](#batch-simulation--statistics)
11. [Sensitivity Analysis](#sensitivity-analysis)
12. [Privacy-Preserving Reports](#privacy-preserving-reports)
12. [Configuration Reference](#configuration-reference)
13. [Worked Examples](#worked-examples)

---

## Overview

The simulation module models two virtual people interacting over time using:

- **Mood dynamics**: Continuous-time Ornstein-Uhlenbeck (mean-reverting) stochastic process
- **Event pushes**: Discrete mood shifts from situations (easy/hard) moderated by "what helps"
- **Relationship state**: Liking and comfort that evolve per interaction
- **Satisfaction**: Derived from liking, comfort, and mood
- **Continuation decision**: Threshold-based with unresolved conflict tracking

All stochastic elements use seeded randomness for reproducibility.

---

## Mood Dynamics (Ornstein-Uhlenbeck Process)

### Continuous-Time SDE

The mood $M(t)$ follows:

$$dM = \theta(\mu - M)dt + \sigma dW$$

Where:
- $\mu$ = long-term baseline (setpoint)
- $\theta$ = mean reversion speed (how fast mood returns to baseline)
- $\sigma$ = noise volatility
- $dW$ = Wiener process increment (Gaussian noise)

### Discrete Euler-Maruyama Step

For timestep $\Delta t = 1$ (one day):

$$M_{t+1} = M_t + \theta(\mu - M_t) + \sigma \cdot \mathcal{N}(0, 1) + \text{event\_push}$$

Then clamped to $[-1, 1]$.

### Personality-Derived Parameters

| Big Five Trait | Effect on Parameters |
|----------------|---------------------|
| Neuroticism (high) | $\sigma \uparrow$ (more volatile), $\mu \downarrow$ (lower baseline) |
| Extraversion (high) | $\mu \uparrow$ (higher baseline) |
| Conscientiousness (high) | $\theta \uparrow$ (faster recovery) |

**Formulas:**

```python
mu = base_mood_mu + 0.3 * extraversion - 0.3 * neuroticism
theta = base_mood_theta * (1.0 + 0.5 * conscientiousness)
sigma = base_mood_sigma * (1.0 + 0.5 * neuroticism)
```

**Defaults (from config):**
- `base_mood_mu = 0.0`
- `base_mood_theta = 0.1`
- `base_mood_sigma = 0.15`

**Example:** Person with Extraversion=0.8, Neuroticism=0.3, Conscientiousness=0.6

```
mu     = 0.0 + 0.3*0.8 - 0.3*0.3 = +0.15
theta  = 0.1 * (1 + 0.5*0.6) = 0.13
sigma  = 0.15 * (1 + 0.5*0.3) = 0.1725
```

---

## Virtual Person Parameters

`VirtualPerson` combines `UserProfile` (taste) + `EmotionalProfile` → derived `MoodParams`.

### MoodParams Fields

| Field | Description | Range | Derived From |
|-------|-------------|-------|--------------|
| `mu` | Long-term mood baseline | [-1, 1] | Big Five |
| `theta` | Mean reversion speed | (0, 1] | Big Five |
| `sigma` | Noise volatility | (0, 1] | Big Five |
| `social_energy_gain` | Mood boost from social events | [0, 1] | SocialEnergy.social_gain |
| `social_energy_drain` | Mood cost from social events | [0, 1] | SocialEnergy.social_drain |
| `alone_recharge` | Mood recovery when alone | [0, 1] | SocialEnergy.alone_recharge |
| `sensitivity_easy` | Multiplier for easy situation pushes | [0, 2] | 1.0 + Neuroticism*0.5 |
| `sensitivity_hard` | Multiplier for hard situation pushes | [0, 2] | 1.0 + Neuroticism*0.5 |
| `helps_effectiveness` | How much "what helps" reduces hard pushes | [0, 1] | 1.0 - Neuroticism*0.3 |
| `conflict_style` | Enum: avoid/accommodate/compromise/collaborate | — | EmotionalProfile |
| `attachment_style` | Enum: secure/anxious/avoidant/disorganized | — | EmotionalProfile |

### Attachment Style Effects

| Style | Liking Update | Comfort Update | Conflict Handling |
|-------|---------------|----------------|-------------------|
| Secure | Normal | Normal | Normal |
| Anxious | 1.2× liking change | 1.2× comfort change | More unresolved conflicts |
| Avoidant | 0.8× liking change | 0.8× comfort change | Faster conflict resolution |
| Disorganized | 1.5× volatility | 1.5× volatility | Unpredictable |

### Conflict Style Effects

| Style | Comfort on Disagreement | Unresolved Conflicts |
|-------|------------------------|---------------------|
| Avoid | -0.02 comfort | +1 unresolved |
| Accommodate | -0.01 comfort | 0 |
| Compromise | 0 | 0 |
| Collaborate | +0.01 comfort | -1 (resolves one) |

---

## Event Push Computation

### Formula

$$\text{push} = \text{base\_push} \times \text{intensity} \times \text{sensitivity} \times \text{helps\_reduction}$$

Where:
- `base_push` = `easy_push_per_intensity` (positive) or `hard_push_per_intensity` (negative)
- `intensity` = user's rating for that situation (0.1–1.0)
- `sensitivity` = person's `sensitivity_easy` or `sensitivity_hard`
- `helps_reduction` = $1 - \text{helps\_effectiveness} \times \text{helps\_rating}$ (only for hard situations)

### Defaults

| Parameter | Default | Config Key |
|-----------|---------|------------|
| Easy push per intensity | +0.02 | `easy_push_per_intensity` |
| Hard push per intensity | -0.02 | `hard_push_per_intensity` |
| Max helps reduction | 0.8 | `helps_reduction_max` |

### Example: Hard Situation "Being Criticized"

Person A: intensity=0.8, sensitivity_hard=1.3, helps_effectiveness=0.7, helps_rating for "validation"=0.9

```
base_push = -0.02 * 0.8 = -0.016
with_sensitivity = -0.016 * 1.3 = -0.0208
helps_reduction = 1 - 0.7 * 0.9 = 0.37
final_push = -0.0208 * 0.37 = -0.0077
```

If no "validation" helps: helps_reduction = 1.0 → final_push = -0.0208

---

## Relationship State Updates

### State Variables (per person, toward the other)

| Variable | Range | Initial | Meaning |
|----------|-------|---------|---------|
| `liking` | [0, 1] | 0.5 | Romantic interest/attraction |
| `comfort` | [0, 1] | 0.5 | Emotional safety/trust |
| `unresolved_conflicts` | [0, ∞) | 0 | Count of unaddressed disagreements |

### Per-Interaction Update

Given `interaction_quality` ∈ [-1, 1] (net mood + event pushes + day type quality):

```python
# Liking update
delta_liking = liking_update_rate * interaction_quality
liking = clamp(liking + delta_liking, 0, 1)

# Comfort update
if interaction_quality < -0.2:  # Hard situation not helped
    delta_comfort = -comfort_hard_penalty
elif interaction_quality > 0.2 and was_helped:  # Hard situation helped
    delta_comfort = comfort_help_bonus
else:  # Neutral/positive
    delta_comfort = comfort_neutral_gain

comfort = clamp(comfort + delta_comfort, 0, 1)
```

### Defaults

| Parameter | Default | Config Key |
|-----------|---------|------------|
| Liking update rate | 0.1 | `liking_update_rate` |
| Comfort update rate | 0.05 | `comfort_update_rate` |
| Comfort hard penalty | 0.05 | `comfort_hard_penalty` |
| Comfort help bonus | 0.02 | `comfort_help_bonus` |
| Comfort neutral gain | 0.01 | `comfort_neutral_gain` |

### Conflict Style Modifiers

Applied to comfort update during disagreement-type days:

```python
if conflict_style == ConflictStyle.AVOID:
    comfort -= 0.02
    unresolved_conflicts += 1
elif conflict_style == ConflictStyle.ACCOMMODATE:
    comfort -= 0.01
elif conflict_style == ConflictStyle.COMPROMISE:
    pass  # no change
elif conflict_style == ConflictStyle.COLLABORATE:
    comfort += 0.01
    unresolved_conflicts = max(0, unresolved_conflicts - 1)
```

### Attachment Style Modifiers

Multiply all liking/comfort deltas:

```python
attachment_multiplier = {
    AttachmentStyle.SECURE: 1.0,
    AttachmentStyle.ANXIOUS: 1.2,
    AttachmentStyle.AVOIDANT: 0.8,
    AttachmentStyle.DISORGANIZED: 1.5,
}[attachment_style]
```

---

## Satisfaction & Continuation

### Satisfaction Formula

$$\text{satisfaction} = 0.4 \times \text{liking} + 0.4 \times \text{comfort} + 0.2 \times \frac{\text{mood} + 1}{2}$$

All components normalized to [0, 1].

### Wants to Continue

Person wants to continue if **ALL** of:
1. `satisfaction >= satisfaction_threshold` (default 0.5)
2. `unresolved_conflicts <= max_unresolved_conflicts` (default 3)
3. `liking > 0.3` (minimum interest floor)

Both must want to continue for relationship to continue (configurable).

---

## First Date Simulation

### DateMoments (Default 8)

| Moment | Base Quality | Situation Trigger | Weight |
|--------|--------------|-------------------|--------|
| Arrival | 0.0 | — | 1.0 |
| Drinks/Ordering | 0.05 | planned_dates (easy) | 1.0 |
| First Conversation | 0.1 | deep_talks (easy) | 1.2 |
| Food/Activity | 0.15 | gaming_together/cooking_together (easy) | 1.0 |
| Personal Topic | 0.05 | being_criticized (hard, if vulnerable) | 0.8 |
| Silence/Lull | -0.05 | — | 0.5 |
| Physical Proximity | 0.1 | — | 1.0 |
| Goodbye | 0.05 | — | 1.0 |

### Simulation Steps

1. Initialize both moods at baseline ($\mu$)
2. For each moment:
   - Apply event push from triggered situation
   - Step mood (OU process)
   - Compute interaction_quality = moment.base_quality + mood_a + mood_b + event_pushes
   - Update liking/comfort for both
3. Return `DateResult` with final moods, liking, comfort, satisfaction, moments log

### DateResult Fields

| Field | Description |
|-------|-------------|
| `final_mood_a`, `final_mood_b` | Mood at end of date |
| `liking_a`, `liking_b` | Liking after date |
| `comfort_a`, `comfort_b` | Comfort after date |
| `satisfaction_a`, `satisfaction_b` | Satisfaction after date |
| `moments` | List of per-moment details |
| `overall_quality` | Average interaction quality |

### Multiple Dates

`simulate_multiple_dates(n, ...)` runs `n` dates with mood continuity (mood carries over between dates, liking/comfort accumulate).

---

## 90-Day Relationship Simulation

### Calendar Generation

90 days generated with:

1. **Weekends** (Sat/Sun): DayType.WEEKEND, date probability ×2
2. **Birthdays**: Random 1-2 days, DayType.BIRTHDAY
3. **Weekdays**: Weighted random from `day_type_weights`

#### Default DayType Weights (weekdays only)

| DayType | Weight | Quality | Example Triggers |
|---------|--------|---------|------------------|
| NORMAL | 0.50 | 0.0 | — |
| DATE | 0.10 | +0.15 | planned_dates, deep_talks, quiet_dinners |
| BUSY_WORK | 0.10 | -0.10 | sudden_schedule_changes, long_phone_calls |
| DISAGREEMENT | 0.08 | -0.25 | conflict_confrontation, being_criticized |
| STRESSFUL | 0.06 | -0.15 | sudden_schedule_changes, being_criticized, meeting_new_people |

#### Date Probability

$$P(\text{date}) = \text{base\_date\_probability} + \text{meet\_freq\_scale} \times \text{meet\_frequency}$$

Where `meet_frequency` ∈ [0, 1] from SocialEnergy. Weekends multiply by `weekend_date_multiplier` (2.0).

### Per-Day Simulation

For each day:
1. Determine day type
2. If date day → run mini-date (3-4 moments from date moments)
3. Else → apply day type quality + triggered situations
4. Step moods (OU + event pushes)
5. Update relationship state (liking, comfort, conflicts)
6. Track weekly satisfaction averages

### RelationshipResult Fields

| Field | Description |
|-------|-------------|
| `final_satisfaction_a`, `final_satisfaction_b` | Day 90 satisfaction |
| `final_liking_a`, `final_liking_b` | Day 90 liking |
| `final_comfort_a`, `final_comfort_b` | Day 90 comfort |
| `unresolved_conflicts_a`, `unresolved_conflicts_b` | Unresolved count |
| `both_want_to_continue` | Boolean |
| `weekly_satisfaction_a`, `weekly_satisfaction_b` | 13-week averages |
| `top_positive_factors` | Most frequent easy situations |
| `top_negative_factors` | Most frequent hard situations |
| `common_hard_moments` | Hard situations that occurred often |
| `days_simulated` | Actual days (may end early) |

---

## Batch Simulation & Statistics

### Run Batch Simulation

`run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed, num_runs)`

For each run $i \in [0, n)$:
1. `run_seed = seed + i * 10000`
2. Generate calendar with `run_seed`
3. Simulate relationship with `run_seed`
4. Evaluate `is_run_good(result, config)`

### "Good Run" Criteria

A run is "good" iff **ALL**:
- `final_satisfaction_a >= satisfaction_threshold`
- `final_satisfaction_b >= satisfaction_threshold`
- `unresolved_conflicts_a <= max_unresolved_conflicts`
- `unresolved_conflicts_b <= max_unresolved_conflicts`
- `both_want_to_continue == True`

### Wilson Score Interval

For binomial proportion (good runs / total runs) with 95% CI:

$$\hat{p} = \frac{x}{n}$$
$$z = 1.96 \text{ (95\%)}$$
$$\text{denom} = 1 + \frac{z^2}{n}$$
$$\text{centre} = \frac{\hat{p} + \frac{z^2}{2n}}{\text{denom}}$$
$$\text{half\_width} = \frac{z \sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{\text{denom}}$$
$$\text{CI} = [\max(0, \text{centre} - \text{half\_width}), \min(1, \text{centre} + \text{half\_width})]$$

### Aggregation Across Runs

#### Weekly Satisfaction

$$\text{weekly\_avg}_w = \frac{1}{n} \sum_{i=1}^n \text{satisfaction}_{i,w}$$

#### Top Factors

Count frequency of each situation across all runs, take top 3.

---

## Sensitivity Analysis

### Purpose

Detect if small parameter changes swing the "good %" significantly, indicating unstable/unreliable prediction.

### Method

1. Run base batch with 50 runs (no sensitivity check)
2. For each parameter in `sensitivity_params`:
   - Create modified config with parameter shifted
   - Run 50-run batch
   - Compute absolute difference from base good %
3. Flag `uncertain = True` if any `max_swing > sensitivity_swing_threshold` (default 15pp)

### Default Sensitivity Params

| Parameter | Variations (relative) |
|-----------|----------------------|
| `satisfaction_threshold` | [-0.05, +0.05] |
| `max_unresolved_conflicts` | [-1, +1] |

### Example Output

```
Base good %: 62.0%
satisfaction_threshold=0.45: 68.0% (+6.0pp)
satisfaction_threshold=0.55: 54.0% (-8.0pp)
max_unresolved_conflicts=2: 58.0% (-4.0pp)
max_unresolved_conflicts=4: 66.0% (+4.0pp)
Max swing: 8.0pp → UNCERTAIN: NO (threshold 15pp)
```

---

## Privacy-Preserving Reports

### What IS Shared (Both See)

| Data | Description |
|------|-------------|
| Shared interests | Exact/fuzzy matches in taste profiles |
| Domain scores | Compatibility per domain (games, movies, etc.) |
| Overall score | Weighted aggregate |
| Conversation starters | Neutral phrasings from common hard moments |
| Batch summary | Good %, CI, weekly trends, top helps/hurts (aggregated) |

### What is NEVER Shared

| Data | Reason |
|------|--------|
| Individual easy/hard situation ratings | Private emotional vulnerabilities |
| Big Five trait scores | Personality details |
| Attachment/conflict styles | Private relationship patterns |
| Specific "what helps" items | Coping strategies |
| Per-run mood trajectories | Raw simulation internals |
| Individual unresolved conflict counts | Relationship dynamics detail |

### Conversation Starter Generation

From `common_hard_moments` (aggregated, not individual):

| Hard Situation | Neutral Phrasing |
|----------------|------------------|
| `loud_crowds` | "How do you feel about crowded places?" |
| `long_phone_calls` | "What's your take on long phone calls?" |
| `surprise_plans` | "Do you like surprise plans or prefer knowing ahead?" |
| `meeting_new_people` | "How do you feel meeting new people?" |
| `being_criticized` | "How do you handle criticism?" |
| `sudden_schedule_changes` | "How do you deal with last-minute changes?" |
| `unexpected_visitors` | "What do you think about unexpected visitors?" |
| `public_speaking` | "How do you feel about public speaking?" |
| `conflict_confrontation` | "How do you prefer to handle disagreements?" |
| `being_ignored` | "How do you feel when messages go unanswered?" |

Only top 3 most common hard moments become starters.

---

## Configuration Reference

### SimulationConfig (dataclass)

```python
@dataclass
class SimulationConfig:
    # Run configuration
    num_runs: int = 200
    seed: int = 42
    confidence_level: float = 0.95

    # "Good run" thresholds
    satisfaction_threshold: float = 0.5
    max_unresolved_conflicts: int = 3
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
    easy_push_per_intensity: float = 0.02
    hard_push_per_intensity: float = -0.02
    helps_reduction_max: float = 0.8

    # Day generation
    base_date_probability: float = 0.10
    meet_freq_scale: float = 0.15
    weekend_date_multiplier: float = 2.0

    # Day type weights (weekdays)
    day_type_weights: dict = {
        "normal": 0.50,
        "date": 0.10,
        "busy_work": 0.10,
        "disagreement": 0.08,
        "stressful": 0.06,
    }

    # Base interaction quality by day type
    day_type_quality: dict = {
        "normal": 0.0,
        "date": 0.15,
        "weekend": 0.10,
        "birthday": 0.20,
        "busy_work": -0.10,
        "disagreement": -0.25,
        "stressful": -0.15,
    }

    # Situation triggers by day type
    situation_triggers: dict = {...}

    # Sensitivity check
    sensitivity_params: dict = {
        "satisfaction_threshold": [-0.05, 0.05],
        "max_unresolved_conflicts": [-1, 1],
    }
    sensitivity_swing_threshold: float = 15.0
```

### Creating Custom Config

```python
from frequency.simulation import SimulationConfig, create_config

# Using create_config helper
config = create_config(
    num_runs=500,
    satisfaction_threshold=0.6,
    base_mood_sigma=0.2,
)

# Or directly
config = SimulationConfig(
    num_runs=500,
    satisfaction_threshold=0.6,
    base_mood_sigma=0.2,
)
```

---

## Worked Examples

### Example 1: Basic Mood Step

**Person:** Extraversion=0.6, Neuroticism=0.4, Conscientiousness=0.5
**Current mood:** -0.2
**No events today**

```python
# Derived params
mu = 0.0 + 0.3*0.6 - 0.3*0.4 = 0.06
theta = 0.1 * (1 + 0.5*0.5) = 0.125
sigma = 0.15 * (1 + 0.5*0.4) = 0.18

# Random draw: N(0,1) = 0.5
mood_next = -0.2 + 0.125*(0.06 - (-0.2)) + 0.18*0.5 + 0
       = -0.2 + 0.125*0.26 + 0.09
       = -0.2 + 0.0325 + 0.09
       = -0.0775
```

### Example 2: Hard Situation with Helps

**Situation:** "being_criticized", intensity=0.9
**Person:** sensitivity_hard=1.4, helps_effectiveness=0.75
**Helps:** "validation" rated 0.8

```python
base_push = -0.02 * 0.9 = -0.018
with_sens = -0.018 * 1.4 = -0.0252
helps_reduction = 1 - 0.75 * 0.8 = 0.4
final_push = -0.0252 * 0.4 = -0.01008
```

Without helps: -0.0252 (2.5× worse)

### Example 3: Disagreement Day with Conflict Styles

**Day type:** DISAGREEMENT (quality = -0.25)
**Situation triggered:** "conflict_confrontation" (hard, intensity=0.7)
**Person A:** ConflictStyle.COLLABORATE, AttachmentStyle.SECURE
**Person B:** ConflictStyle.AVOID, AttachmentStyle.ANXIOUS

**Interaction quality computation:**
- Base day quality: -0.25
- Event push A: -0.02 * 0.7 * 1.2 * 1.0 = -0.0168
- Event push B: -0.02 * 0.7 * 1.3 * 1.0 = -0.0182
- Mood A (assume): 0.1, Mood B: -0.1
- Total quality = -0.25 -0.0168 -0.0182 + 0.1 - 0.1 = -0.285

**Updates (A):**
- Δliking = 0.1 * -0.285 * 1.0 = -0.0285
- Δcomfort = collaborate bonus +0.01 (resolves conflict)
- unresolved_conflicts = max(0, prev - 1)

**Updates (B):**
- Δliking = 0.1 * -0.285 * 1.2 = -0.0342 (anxious amplifies)
- Δcomfort = avoid penalty -0.02
- unresolved_conflicts = prev + 1

### Example 4: Batch Simulation Wilson CI

**Results:** 200 runs, 134 good (67%)

```python
x = 134, n = 200, z = 1.96
p_hat = 134/200 = 0.67
denom = 1 + 1.96^2/200 = 1.0192
centre = (0.67 + 1.96^2/400) / 1.0192 = 0.672
half_width = (1.96 * sqrt(0.67*0.33/200 + 1.96^2/160000)) / 1.0192 = 0.065
CI = [0.607, 0.737] → [60.7%, 73.7%]
```

### Example 5: Sensitivity Swing Calculation

**Base (50 runs):** 32 good = 64%
**Variation 1 (threshold=0.45):** 36 good = 72% → diff = 8pp
**Variation 2 (threshold=0.55):** 26 good = 52% → diff = 12pp
**Variation 3 (conflicts=2):** 28 good = 56% → diff = 8pp
**Variation 4 (conflicts=4):** 35 good = 70% → diff = 6pp

Max swing = 12pp < 15pp threshold → **NOT uncertain**

If threshold=0.55 gave 45% (19pp swing) → **UNCERTAIN = True**

---

## CLI Usage

```bash
# Demo simulation (10 runs, seed 42)
frequency simulate-demo --runs 10 --seed 42

# Full batch simulation (200 runs default)
frequency simulate --runs 200 --seed 123

# With custom config
frequency simulate --runs 500 --threshold 0.6 --max-conflicts 2
```

---

## API Usage

```python
from frequency import (
    VirtualPerson, UserProfile, EmotionalProfile,
    SimulationConfig, run_batch_simulation,
    simulate_first_date, simulate_relationship
)

# Create people
person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

# Single date
date_result = simulate_first_date(person_a, person_b, seed=42)

# 90-day relationship
calendar = generate_calendar(person_a, person_b, seed=42)
rel_result = simulate_relationship(person_a, person_b, profile_a, profile_b,
                                    calendar=calendar, seed=42)

# Batch with stats
config = SimulationConfig(num_runs=200, seed=42)
batch_result = run_batch_simulation(person_a, person_b, profile_a, profile_b,
                                     config, seed=42)
print(batch_result.summary)
```

---

## Version History

| Version | Changes |
|---------|---------|
| 0.1.0 | Initial simulation module: mood dynamics, dates, relationships, batch stats |

---

*Generated from Frequency source code. All formulas match implementation in `src/frequency/simulation/`.*