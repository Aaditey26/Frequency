# Compatibility Engine Scoring Mathematics

## Overview

This document describes the principled algorithm for computing taste compatibility between two user profiles across 11 domains (games, movies, TV series, OTT items, books, YouTube channels, artists, albums, songs, interests, hobbies).

## Algorithm Summary

For each domain shared by both users:

1. **Entity Resolution** — Match items one-to-one using exact IDs / normalized names first, then fuzzy matching above threshold (default 0.90), greedy best-first. Each item matches at most one item.

2. **Weighted Jaccard (J)** — Compute similarity on matched entities using affinity weights:
   ```
   J = Σ min(wA, wB) / Σ max(wA, wB)
   ```
   where `w = affinity_weight` (rating/10, default 0.5). For matched pairs use both weights; for unmatched items, the other side's weight is 0.

3. **Tag Cosine Similarity (C)** — Build affinity-weighted tag vectors per user, compute IDF over both profiles' items (with smoothing), then cosine similarity.

4. **Domain Score (S)** — Combine J and C:
   ```
   S = α × J + (1 − α) × C
   ```
   where `α = domain_alpha` (default 0.7). If either profile has fewer than `min_items_for_tags` items with tags (default 2), tag similarity is skipped and `S = J`.

5. **Confidence** — Small-sample adjustment factor:
   ```
   conf = n_union / (n_union + k)
   ```
   where `n_union` = total unique items (matched + unmatched from both sides), `k = confidence_k` (default 3.0).

6. **Raw Domain Score** — Displayed as `S × 100` (0–100). **No prior shrinkage.**

7. **Overall Score** — Weighted mean of raw domain scores, where each domain's weight is scaled by its confidence:
   ```
   overall = Σ (S_d × weight_d × conf_d) / Σ (weight_d × conf_d)
   ```
   Low-confidence domains contribute less to the overall score.

## Configuration Parameters (ScoringConfig)

| Parameter | Default | Description |
|-----------|---------|-------------|
| `fuzzy_name_threshold` | 0.90 | Minimum rapidfuzz ratio (0–1) for fuzzy match |
| `block_sequel_fuzzy_match` | true | Block matches differing only by sequel number |
| `domain_alpha` | 0.7 | Weight of Jaccard vs tag cosine in domain score |
| `idf_smoothing` | 1.0 | Add-k smoothing for IDF computation |
| `min_items_for_tags` | 2 | Min items with tags to compute tag similarity |
| `confidence_k` | 3.0 | Confidence parameter (n_union / (n_union + k)) |
| `confidence_prior` | 50.0 | Prior score (used only if confidence weighting disabled) |
| `default_affinity_weight` | 0.5 | Default weight when affinity not specified |

## Entity Resolution Details

### Exact Matching (Priority 1)
- **Songs**: ISRC, Spotify ID, MusicBrainz ID
- **All types**: Normalized name (lowercase, stripped)

### Fuzzy Matching (Priority 2)
- Uses rapidfuzz `ratio` scorer
- Threshold: `fuzzy_name_threshold` (default 0.90 → 90%)
- **Sequel blocking**: If enabled, names differing only by trailing number/roman numeral are never fuzzy-matched (e.g., "Fallout 3" vs "Fallout 4")

### Greedy Best-First
1. All exact matches first
2. Then fuzzy matches in order of best score
3. Each item matches at most once

## Weighted Jaccard Formula

For each matched pair `(a, b)`:
- `wA = a.affinity_weight` (or `default_affinity_weight`)
- `wB = b.affinity_weight` (or `default_affinity_weight`)
- Contribution to numerator: `min(wA, wB)`
- Contribution to denominator: `max(wA, wB)`

For each unmatched item in A:
- `wA = a.affinity_weight`
- Contribution: numerator `0`, denominator `wA`

For each unmatched item in B:
- `wB = b.affinity_weight`
- Contribution: numerator `0`, denominator `wB`

```
J = sum(min(wA, wB)) / sum(max(wA, wB))
n_union = matched_pairs + unmatched_A + unmatched_B
```

## Tag Cosine Similarity

1. Collect all tags from both profiles' items
2. Compute document frequency `df(t)` = number of items containing tag `t`
3. Compute IDF with smoothing:
   ```
   idf(t) = log((N + 1) / (df(t) + smoothing)) + 1
   ```
   where `N = total items in both profiles`
4. Build affinity-weighted tag vector per user:
   ```
   vector_u[t] = Σ (item.affinity_weight × idf(t)) over items containing t
   ```
5. Cosine similarity of the two vectors:
   ```
   C = (vA · vB) / (||vA|| × ||vB||)
   ```

## Domain Score Composition

```
has_tags = (items_with_tags_A ≥ min_items_for_tags) AND (items_with_tags_B ≥ min_items_for_tags)

if has_tags:
    S = α × J + (1 − α) × C
else:
    S = J  # Tag similarity skipped, Jaccard only
```

**Displayed domain score** = `S × 100` (0–100)

**Confidence** = `n_union / (n_union + k)` (0–1)

## Overall Score

```
effective_weight_d = domain_weight_d × confidence_d
overall = Σ (raw_score_d × effective_weight_d) / Σ effective_weight_d
```

If all confidences are 0, falls back to equal-weighted mean of raw scores.

## Song-Level Compatibility

Pairwise song matches use legacy scoring (exact match = 100, fuzzy/artist/album/genre/audio weighted combination, capped at 85 for non-exact). Per-song ratings against a user's taste profile use the same legacy method.

## Examples

### Identical Profiles (10 items each)
- `n_union = 10`, `conf = 10/(10+3) ≈ 0.77`
- `J = 1.0`, `C = 1.0`, `S = 1.0`
- Raw score = 100, Overall = 100

### Identical Profiles (1 item each)
- `n_union = 1`, `conf = 1/(1+3) = 0.25`
- `J = 1.0`, `C = 0.0` (insufficient items for tags)
- `S = 1.0`, Raw score = 100
- Overall = 100 × 0.25 / 0.25 = 100 (single domain)
- **Note**: Confidence only affects weight in multi-domain overall; single-domain overall = raw score

### Disjoint Profiles (10 items each, no matches)
- `n_union = 20`, `conf = 20/23 ≈ 0.87`
- `J = 0.0`, `C = 0.0`, `S = 0.0`
- Raw score = 0, Overall = 0

### Fallout 3 vs Fallout 4
- Names differ only by sequel number → fuzzy match blocked
- No exact match → no entity match
- `J = 0.0`, `C` depends on tags
- Raw score reflects tag overlap only

## Changes from Previous Version

| Aspect | Old | New |
|--------|-----|-----|
| Fuzzy threshold | 0.75 | 0.90 |
| Sequel fuzzy blocking | No | Yes (configurable) |
| Domain score display | Adjusted (shrunk to prior) | Raw S × 100 |
| Confidence use | Shrink score toward prior | Scale domain weight in overall |
| Prior parameter | Affects displayed score | Unused for display (kept for compat) |
| Identical 1-item profiles | ~62 (with defaults) | 100 (raw), overall weighted by conf |