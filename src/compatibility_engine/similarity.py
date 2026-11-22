"""
Similarity computation utilities for the compatibility engine.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from rapidfuzz import fuzz, process

from .models import AudioFeatures, BaseItem, SongItem


def jaccard_similarity(set_a: set[str], set_b: set[str]) -> float:
    """Compute Jaccard similarity between two sets."""
    if not set_a and not set_b:
        # Both empty - no meaningful overlap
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
    # Clamp to [-1, 1] to handle floating point precision issues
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


def fuzzy_name_match(name_a: str, name_b: str, threshold: float = 0.75) -> tuple[bool, float]:
    """
    Check if two names match fuzzily.
    Returns (is_match, similarity_score_0_100).
    """
    score = fuzz.ratio(name_a.lower().strip(), name_b.lower().strip())
    return score >= threshold * 100, score / 100.0


def find_best_fuzzy_match(
    query: str, choices: list[str], threshold: float = 0.85
) -> tuple[str | None, float]:
    """Find the best fuzzy match for query in choices."""
    if not choices:
        return None, 0.0
    result = process.extractOne(query, choices, scorer=fuzz.ratio)
    if result:
        match, score, _ = result
        if score >= threshold * 100:
            return match, score / 100.0
    return None, 0.0


def compute_tag_overlap(item_a: BaseItem, item_b: BaseItem) -> float:
    """Compute Jaccard similarity on combined tags and genres."""
    tags_a = item_a.all_tags()
    tags_b = item_b.all_tags()
    return jaccard_similarity(tags_a, tags_b)


def compute_audio_similarity(
    features_a: AudioFeatures | None, features_b: AudioFeatures | None
) -> float | None:
    """
    Compute similarity between two audio feature vectors.
    Returns None if either lacks features.
    """
    if not features_a or not features_b:
        return None
    if not features_a.has_features() or not features_b.has_features():
        return None

    vec_a = features_a.to_vector()
    vec_b = features_b.to_vector()
    return cosine_similarity(vec_a, vec_b)


def compute_song_similarity(song_a: SongItem, song_b: SongItem) -> dict[str, Any]:
    """
    Compute detailed similarity breakdown between two songs.
    Returns dict with all similarity components.
    """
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

    # Genre-specific overlap (subset of tags)
    genres_a = set(g.lower().strip() for g in song_a.genres)
    genres_b = set(g.lower().strip() for g in song_b.genres)
    result["genre_overlap"] = jaccard_similarity(genres_a, genres_b)

    # Audio feature similarity
    result["audio_similarity"] = compute_audio_similarity(song_a.audio_features, song_b.audio_features)

    # Affinity bonus (average of both songs' affinity weights)
    result["affinity_bonus"] = (song_a.affinity_weight + song_b.affinity_weight) / 2.0

    return result


def compute_item_similarity(item_a: BaseItem, item_b: BaseItem) -> dict[str, Any]:
    """
    Compute similarity between two generic taste items.
    """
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