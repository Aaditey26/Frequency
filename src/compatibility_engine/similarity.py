"""
Similarity computation utilities for the compatibility engine.

Principled Algorithm:
1. Entity Resolution: Match items one-to-one using exact IDs / normalized names first,
   then rapidfuzz above configurable threshold, greedy best-first.
2. Weighted Jaccard: w = affinity_weight (rating/10, default 0.5).
   J = sum(min(wA,wB)) / sum(max(wA,wB)) over union of matched/unmatched items.
3. Tag Similarity: Affinity-weighted tag vectors per user, IDF computed over both
   profiles' items (smoothed), cosine similarity.
4. Domain Score: S = alpha * J + (1 - alpha) * C, alpha configurable (default 0.7).
5. Small-Sample Confidence: conf = n_union / (n_union + k).
   S_adj = conf * S + (1 - conf) * prior. Report conf in output.
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

import numpy as np
from rapidfuzz import fuzz, process

from .config import ScoringConfig
from .models import AudioFeatures, BaseItem, SongItem


def jaccard_similarity(set_a: set[str], set_b: set[str]) -> float:
    """Compute Jaccard similarity between two sets."""
    if not set_a and not set_b:
        return 0.0
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union > 0 else 0.0


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not vec_a or not vec_b:
        return 0.0
    a = np.array(vec_a, dtype=np.float64)
    b = np.array(vec_b, dtype=np.float64)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    sim = float(np.dot(a, b) / (norm_a * norm_b))
    return max(-1.0, min(1.0, sim))


def euclidean_distance(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute Euclidean distance between two vectors."""
    if not vec_a or not vec_b:
        return float("inf")
    a = np.array(vec_a, dtype=np.float64)
    b = np.array(vec_b, dtype=np.float64)
    return float(np.linalg.norm(a - b))


def normalized_euclidean_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Convert Euclidean distance to 0-1 similarity (1 = identical)."""
    dist = euclidean_distance(vec_a, vec_b)
    max_possible = math.sqrt(len(vec_a)) if vec_a else 1.0
    return max(0.0, 1.0 - (dist / max_possible))


import re


def _differs_only_by_sequel_number(name_a: str, name_b: str) -> bool:
    """
    Check if two names differ only by a sequel number/marker.
    E.g., "Fallout 3" vs "Fallout 4", "Witcher 2" vs "The Witcher 3", "Mass Effect 1" vs "Mass Effect 2"
    """
    # Normalize: lowercase, strip
    a = name_a.lower().strip()
    b = name_b.lower().strip()

    if a == b:
        return False

    # Pattern: base name + space + number (or roman numeral)
    # e.g., "fallout 3" -> base="fallout", num="3"
    def extract_base_and_num(name: str) -> tuple[str, str | None]:
        # Match trailing number (arabic or roman)
        match = re.match(r'^(.+?)\s+(?:\d+|[ivxlcdm]+)$', name)
        if match:
            return match.group(1).strip(), match.group(0).split()[-1]
        return name, None

    base_a, num_a = extract_base_and_num(a)
    base_b, num_b = extract_base_and_num(b)

    # If both have numbers and same base, they differ only by sequel number
    if num_a and num_b and base_a == base_b:
        return True

    # Also check: one has number, other doesn't but base matches
    # e.g., "fallout" vs "fallout 3" - these could be the same franchise
    if (num_a and not num_b and base_a == b) or (num_b and not num_a and base_b == a):
        return True

    return False


def fuzzy_name_match(name_a: str, name_b: str, threshold: float = 0.90, block_sequel: bool = True) -> tuple[bool, float]:
    """
    Check if two names match fuzzily.
    Returns (is_match, similarity_score_0_1).

    If block_sequel is True, never match names that differ only by sequel number.
    """
    # Block sequel-only differences
    if block_sequel and _differs_only_by_sequel_number(name_a, name_b):
        return False, 0.0

    score = fuzz.ratio(name_a.lower().strip(), name_b.lower().strip())
    return score >= threshold * 100, score / 100.0


def find_best_fuzzy_match(
    query: str, choices: list[str], threshold: float = 0.90, block_sequel: bool = True
) -> tuple[str | None, float]:
    """Find the best fuzzy match for query in choices."""
    if not choices:
        return None, 0.0
    result = process.extractOne(query, choices, scorer=fuzz.ratio)
    if result:
        match, score, _ = result
        if score >= threshold * 100:
            # Check sequel block
            if block_sequel and _differs_only_by_sequel_number(query, match):
                return None, 0.0
            return match, score / 100.0
    return None, 0.0


# =============================================================================
# New Principled Algorithm Functions
# =============================================================================

def resolve_entities(
    items_a: list[BaseItem],
    items_b: list[BaseItem],
    config: ScoringConfig,
) -> tuple[list[tuple[BaseItem, BaseItem]], list[BaseItem], list[BaseItem]]:
    """
    Entity Resolution: Match items one-to-one.

    Priority:
    1. Exact ID match (ISRC, Spotify ID, MusicBrainz ID for songs; normalized name for others)
    2. Fuzzy name match above threshold (rapidfuzz ratio)

    Greedy best-first: each item matches at most one item.

    Returns:
        - matched_pairs: list of (item_a, item_b) tuples
        - unmatched_a: items from A with no match
        - unmatched_b: items from B with no match
    """
    matched_pairs: list[tuple[BaseItem, BaseItem]] = []
    used_b_indices: set[int] = set()

    # Build lookup for exact ID matching (for songs)
    id_to_b_idx: dict[str, int] = {}
    name_to_b_idx: dict[str, int] = {}

    for idx, item_b in enumerate(items_b):
        if isinstance(item_b, SongItem):
            if item_b.isrc:
                id_to_b_idx[f"isrc:{item_b.isrc.lower()}"] = idx
            if item_b.spotify_id:
                id_to_b_idx[f"spotify:{item_b.spotify_id.lower()}"] = idx
            if item_b.musicbrainz_id:
                id_to_b_idx[f"mb:{item_b.musicbrainz_id.lower()}"] = idx
        # Normalized name for all items
        name_to_b_idx[item_b.normalized_name()] = idx

    # Pass 1: Exact ID matches (highest priority)
    for item_a in items_a:
        match_b_idx = None
        if isinstance(item_a, SongItem):
            if item_a.isrc and f"isrc:{item_a.isrc.lower()}" in id_to_b_idx:
                match_b_idx = id_to_b_idx[f"isrc:{item_a.isrc.lower()}"]
            elif item_a.spotify_id and f"spotify:{item_a.spotify_id.lower()}" in id_to_b_idx:
                match_b_idx = id_to_b_idx[f"spotify:{item_a.spotify_id.lower()}"]
            elif item_a.musicbrainz_id and f"mb:{item_a.musicbrainz_id.lower()}" in id_to_b_idx:
                match_b_idx = id_to_b_idx[f"mb:{item_a.musicbrainz_id.lower()}"]

        # Exact normalized name match (for all item types)
        if match_b_idx is None and item_a.normalized_name() in name_to_b_idx:
            match_b_idx = name_to_b_idx[item_a.normalized_name()]

        if match_b_idx is not None and match_b_idx not in used_b_indices:
            matched_pairs.append((item_a, items_b[match_b_idx]))
            used_b_indices.add(match_b_idx)

    # Pass 2: Fuzzy name matches
    remaining_a = [item for item in items_a if not any(item is p[0] for p in matched_pairs)]
    remaining_b = [(idx, item) for idx, item in enumerate(items_b) if idx not in used_b_indices]

    # Build name list for fuzzy matching
    name_to_remaining_b_idx = {item.normalized_name(): idx for idx, item in remaining_b}
    names_b = list(name_to_remaining_b_idx.keys())

    block_sequel = getattr(config, 'block_sequel_fuzzy_match', True)
    for item_a in remaining_a:
        match_name, score = find_best_fuzzy_match(
            item_a.normalized_name(), names_b, config.fuzzy_name_threshold, block_sequel
        )
        if match_name:
            match_b_idx = name_to_remaining_b_idx[match_name]
            matched_pairs.append((item_a, items_b[match_b_idx]))
            used_b_indices.add(match_b_idx)
            names_b.remove(match_name)

    # Determine unmatched items using indices
    matched_a_indices = set()
    for idx_a, item_a in enumerate(items_a):
        for p_a, _ in matched_pairs:
            if p_a is item_a:
                matched_a_indices.add(idx_a)
                break

    unmatched_a = [item for idx, item in enumerate(items_a) if idx not in matched_a_indices]
    unmatched_b = [item for idx, item in enumerate(items_b) if idx not in used_b_indices]

    return matched_pairs, unmatched_a, unmatched_b

    # Determine unmatched items
    matched_a = {p[0] for p in matched_pairs}
    matched_b = {p[1] for p in matched_pairs}

    unmatched_a = [item for item in items_a if item not in matched_a]
    unmatched_b = [item for item in items_b if item not in matched_b]

    return matched_pairs, unmatched_a, unmatched_b


def weighted_jaccard(
    items_a: list[BaseItem],
    items_b: list[BaseItem],
    matched_pairs: list[tuple[BaseItem, BaseItem]],
    default_weight: float = 0.5,
) -> tuple[float, int]:
    """
    Compute Weighted Jaccard similarity.

    J = sum(min(wA, wB)) / sum(max(wA, wB))

    For matched pairs: wA = item_a.affinity_weight, wB = item_b.affinity_weight
    For unmatched items: wA = item.affinity_weight, wB = 0 (or vice versa)

    Returns (jaccard_score, n_union)
    """
    sum_min = 0.0
    sum_max = 0.0
    # Use object id() for hashing since Pydantic models aren't hashable
    matched_a_ids = {id(p[0]) for p in matched_pairs}
    matched_b_ids = {id(p[1]) for p in matched_pairs}

    # Matched pairs
    for item_a, item_b in matched_pairs:
        w_a = item_a.affinity_weight if item_a.affinity_weight > 0 else default_weight
        w_b = item_b.affinity_weight if item_b.affinity_weight > 0 else default_weight
        sum_min += min(w_a, w_b)
        sum_max += max(w_a, w_b)

    # Unmatched in A
    for item_a in items_a:
        if id(item_a) not in matched_a_ids:
            w_a = item_a.affinity_weight if item_a.affinity_weight > 0 else default_weight
            sum_min += 0.0  # min(w_a, 0) = 0
            sum_max += w_a   # max(w_a, 0) = w_a

    # Unmatched in B
    for item_b in items_b:
        if id(item_b) not in matched_b_ids:
            w_b = item_b.affinity_weight if item_b.affinity_weight > 0 else default_weight
            sum_min += 0.0
            sum_max += w_b

    n_union = len(matched_pairs) + len([i for i in items_a if id(i) not in matched_a_ids]) + len([i for i in items_b if id(i) not in matched_b_ids])

    if sum_max == 0:
        return 0.0, n_union

    return sum_min / sum_max, n_union


def compute_idf(tag_counts: dict[str, int], total_docs: int, smoothing: float = 1.0) -> dict[str, float]:
    """
    Compute Inverse Document Frequency with smoothing.

    idf(t) = log((N + 1) / (df(t) + smoothing)) + 1

    Using smoothed IDF to handle tiny corpora.
    """
    idf = {}
    for tag, df in tag_counts.items():
        idf[tag] = math.log((total_docs + 1) / (df + smoothing)) + 1
    return idf


def build_tag_vectors(
    items: list[BaseItem],
    idf: dict[str, float],
    default_weight: float = 0.5,
) -> dict[str, float]:
    """
    Build affinity-weighted tag vector for a user's items.

    Vector[tag] = sum(affinity_weight * idf(tag)) over all items containing tag
    """
    vector = Counter()
    for item in items:
        weight = item.affinity_weight if item.affinity_weight > 0 else default_weight
        for tag in item.all_tags():
            if tag in idf:
                vector[tag] += weight * idf[tag]
    return dict(vector)


def tag_cosine_similarity(
    items_a: list[BaseItem],
    items_b: list[BaseItem],
    config: ScoringConfig,
    default_weight: float = 0.5,
) -> float:
    """
    Compute IDF-weighted cosine similarity of tag vectors.

    If no tags exist in either profile, returns 0.0 (caller should renormalize).
    """
    # Collect all tags from both profiles
    all_tags = set()
    for item in items_a + items_b:
        all_tags.update(item.all_tags())

    if not all_tags:
        return 0.0

    # Compute document frequencies (number of items containing each tag)
    tag_counts = Counter()
    for item in items_a + items_b:
        for tag in item.all_tags():
            tag_counts[tag] += 1

    total_docs = len(items_a) + len(items_b)
    idf = compute_idf(tag_counts, total_docs, config.idf_smoothing)

    # Build weighted tag vectors
    vec_a = build_tag_vectors(items_a, idf, default_weight)
    vec_b = build_tag_vectors(items_b, idf, default_weight)

    # Convert to aligned vectors
    all_keys = sorted(set(vec_a.keys()) | set(vec_b.keys()))
    if not all_keys:
        return 0.0

    v_a = [vec_a.get(k, 0.0) for k in all_keys]
    v_b = [vec_b.get(k, 0.0) for k in all_keys]

    return cosine_similarity(v_a, v_b)


def compute_domain_score(
    items_a: list[BaseItem],
    items_b: list[BaseItem],
    config: ScoringConfig,
    default_weight: float = 0.5,
    alpha: float | None = None,
) -> dict[str, Any]:
    """
    Compute principled domain score.

    Returns dict with:
    - entity_jaccard: Weighted Jaccard on matched entities (J)
    - tag_cosine: IDF-weighted tag cosine similarity (C)
    - combined_score: Raw S = alpha * J + (1 - alpha) * C (0-1 scale)
    - raw_score: Raw S * 100 (0-100 scale) - this is the displayed domain score
    - confidence: conf = n_union / (n_union + k) - used for weight scaling in overall
    - n_union: size of union for confidence computation
    - matched_pairs: list of matched item pairs
    - unmatched_a, unmatched_b: unmatched items

    Note: The raw score is NOT shrunk toward a prior. Confidence is reported separately
    and used only to scale domain weights in the overall mean.
    """
    if alpha is None:
        alpha = config.domain_alpha

    if not items_a or not items_b:
        return {
            "entity_jaccard": 0.0,
            "tag_cosine": 0.0,
            "combined_score": 0.0,
            "raw_score": 0.0,
            "confidence": 0.0,
            "n_union": 0,
            "matched_pairs": [],
            "unmatched_a": items_a,
            "unmatched_b": items_b,
        }

    # Step 1: Entity Resolution
    matched_pairs, unmatched_a, unmatched_b = resolve_entities(items_a, items_b, config)

    # Step 2: Weighted Jaccard
    jaccard_score, n_union = weighted_jaccard(
        items_a, items_b, matched_pairs, default_weight
    )

    # Step 3: Tag Cosine Similarity
    # Only compute if both sides have enough items with tags
    items_with_tags_a = [i for i in items_a if i.all_tags()]
    items_with_tags_b = [i for i in items_b if i.all_tags()]

    if len(items_with_tags_a) >= config.min_items_for_tags and len(items_with_tags_b) >= config.min_items_for_tags:
        tag_cosine = tag_cosine_similarity(items_a, items_b, config, default_weight)
        has_tags = True
    else:
        tag_cosine = 0.0
        has_tags = False

    # Step 4: Combine (raw score, not adjusted)
    if has_tags:
        combined = alpha * jaccard_score + (1 - alpha) * tag_cosine
    else:
        # No tags: use only Jaccard, renormalize (alpha effectively becomes 1.0)
        combined = jaccard_score

    # Step 5: Small-sample confidence (for weight scaling only)
    confidence = n_union / (n_union + config.confidence_k) if n_union > 0 else 0.0

    # Raw score 0-100 (NOT adjusted toward prior)
    raw_score = combined * 100

    return {
        "entity_jaccard": jaccard_score,
        "tag_cosine": tag_cosine,
        "combined_score": combined,
        "raw_score": raw_score,
        "confidence": confidence,
        "n_union": n_union,
        "matched_pairs": matched_pairs,
        "unmatched_a": unmatched_a,
        "unmatched_b": unmatched_b,
    }


# =============================================================================
# Legacy Functions (kept for backward compatibility)
# =============================================================================

def compute_tag_overlap(item_a: BaseItem, item_b: BaseItem) -> float:
    """Compute Jaccard similarity on combined tags and genres (legacy)."""
    tags_a = item_a.all_tags()
    tags_b = item_b.all_tags()
    return jaccard_similarity(tags_a, tags_b)


def compute_audio_similarity(
    features_a: AudioFeatures | None, features_b: AudioFeatures | None
) -> float | None:
    """Compute similarity between two audio feature vectors (legacy)."""
    if not features_a or not features_b:
        return None
    if not features_a.has_features() or not features_b.has_features():
        return None
    vec_a = features_a.to_vector()
    vec_b = features_b.to_vector()
    return cosine_similarity(vec_a, vec_b)


def compute_song_similarity(song_a: SongItem, song_b: SongItem) -> dict[str, Any]:
    """Compute detailed similarity breakdown between two songs (legacy)."""
    result = {
        "exact_match": False,
        "fuzzy_match": False,
        "shared_ids": [],
        "shared_names": [],
        "tag_overlap": 0.0,
        "genre_overlap": 0.0,
        "audio_similarity": None,
        "artist_overlap": False,
        "album_overlap": False,
        "affinity_bonus": 0.0,
    }

    # Exact match on IDs
    if song_a.isrc and song_b.isrc and song_a.isrc == song_b.isrc:
        result["exact_match"] = True
        result["shared_ids"].append(f"ISRC:{song_a.isrc}")
    if song_a.spotify_id and song_b.spotify_id and song_a.spotify_id == song_b.spotify_id:
        result["exact_match"] = True
        result["shared_ids"].append(f"Spotify:{song_a.spotify_id}")
    if song_a.musicbrainz_id and song_b.musicbrainz_id and song_a.musicbrainz_id == song_b.musicbrainz_id:
        result["exact_match"] = True
        result["shared_ids"].append(f"MusicBrainz:{song_a.musicbrainz_id}")

    # Exact match on normalized names
    if not result["exact_match"]:
        name_a = song_a.normalized_name()
        name_b = song_b.normalized_name()
        if name_a == name_b:
            result["exact_match"] = True
            result["shared_names"].append(song_a.name)

    # Fuzzy name match
    if not result["exact_match"]:
        is_fuzzy, score = fuzzy_name_match(song_a.name, song_b.name)
        if is_fuzzy:
            result["fuzzy_match"] = True
            result["shared_names"].append(f"{song_a.name} ~ {song_b.name} ({score:.0%})")

    # Artist overlap
    artists_a = set(a.lower().strip() for a in song_a.artists)
    artists_b = set(a.lower().strip() for a in song_b.artists)
    shared_artists = artists_a & artists_b
    if shared_artists:
        result["artist_overlap"] = True
        result["shared_names"].extend([f"Artist: {a}" for a in shared_artists])

    # Album overlap
    if song_a.album and song_b.album:
        if song_a.album.lower().strip() == song_b.album.lower().strip():
            result["album_overlap"] = True
            result["shared_names"].append(f"Album: {song_a.album}")

    # Tag/genre overlap
    result["tag_overlap"] = compute_tag_overlap(song_a, song_b)

    genres_a = set(g.lower().strip() for g in song_a.genres)
    genres_b = set(g.lower().strip() for g in song_b.genres)
    result["genre_overlap"] = jaccard_similarity(genres_a, genres_b)

    # Audio feature similarity
    result["audio_similarity"] = compute_audio_similarity(song_a.audio_features, song_b.audio_features)

    # Affinity bonus
    result["affinity_bonus"] = (song_a.affinity_weight + song_b.affinity_weight) / 2.0

    return result


def compute_item_similarity(item_a: BaseItem, item_b: BaseItem) -> dict[str, Any]:
    """Compute similarity between two generic taste items (legacy)."""
    result = {
        "exact_match": False,
        "fuzzy_match": False,
        "shared_ids": [],
        "shared_names": [],
        "tag_overlap": 0.0,
        "genre_overlap": 0.0,
        "affinity_bonus": 0.0,
    }

    # Exact match on normalized names
    if item_a.normalized_name() == item_b.normalized_name():
        result["exact_match"] = True
        result["shared_names"].append(item_a.name)

    # Fuzzy match
    if not result["exact_match"]:
        is_fuzzy, score = fuzzy_name_match(item_a.name, item_b.name)
        if is_fuzzy:
            result["fuzzy_match"] = True
            result["shared_names"].append(f"{item_a.name} ~ {item_b.name} ({score:.0%})")

    # Tag/genre overlap
    result["tag_overlap"] = compute_tag_overlap(item_a, item_b)

    genres_a = set(g.lower().strip() for g in item_a.genres)
    genres_b = set(g.lower().strip() for g in item_b.genres)
    result["genre_overlap"] = jaccard_similarity(genres_a, genres_b)

    # Affinity bonus
    result["affinity_bonus"] = (item_a.affinity_weight + item_b.affinity_weight) / 2.0

    return result