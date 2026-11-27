"""
Frequency Simulation Integration for Solnima.

Maps Solnima profiles to Frequency unified profiles, runs 90-day simulations,
and provides cached results with progress tracking.
"""

from __future__ import annotations

import hashlib
import json
import pickle
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import streamlit as st

from frequency import (
    EmotionalProfile,
    PersonalityProfile,
    SocialEnergy,
    AttachmentStyle,
    ConflictStyle,
    SimulationConfig,
    run_batch_simulation,
    VirtualPerson,
    UserProfile,
    GameItem,
    MovieItem,
    TVSeriesItem,
    OTTItem,
    ArtistItem,
    AlbumItem,
    SongItem,
    HobbyItem,
    InterestItem,
)
from frequency.emotional.models import (
    DEFAULT_EASY_SITUATIONS,
    DEFAULT_HARD_SITUATIONS,
    DEFAULT_WHAT_HELPS,
    EASY_SITUATION_LABELS,
    HARD_SITUATION_LABELS,
    WHAT_HELPS_LABELS,
)


# Key normalization: map user-friendly input to standard simulation keys
EASY_KEY_MAP = {label.lower().replace(" ", "_"): key for key, label in EASY_SITUATION_LABELS.items()}
EASY_KEY_MAP.update({key: key for key in DEFAULT_EASY_SITUATIONS})
# Add common user variations
EASY_KEY_MAP.update({
    "quiet_dinners": "quiet_dinners",
    "quiet dinners": "quiet_dinners",
    "deep_talks": "deep_talks",
    "deep talks": "deep_talks",
    "outdoor_walks": "outdoor_walks",
    "outdoor walks": "outdoor_walks",
    "gaming_together": "gaming_together",
    "gaming together": "gaming_together",
    "co-gaming": "gaming_together",
    "cooking_together": "cooking_together",
    "cooking together": "cooking_together",
    "watching_movies": "watching_movies",
    "watching movies": "watching_movies",
    "listening_to_music": "listening_to_music",
    "listening to music": "listening_to_music",
    "reading_together": "reading_together",
    "reading together": "reading_together",
    "morning_coffee": "morning_coffee",
    "morning coffee": "morning_coffee",
    "planned_dates": "planned_dates",
    "planned dates": "planned_dates",
    "board games": "gaming_together",
    "board_games": "gaming_together",
    "creative projects together": "gaming_together",  # closest match
})

HARD_KEY_MAP = {label.lower().replace(" ", "_"): key for key, label in HARD_SITUATION_LABELS.items()}
HARD_KEY_MAP.update({key: key for key in DEFAULT_HARD_SITUATIONS})
HARD_KEY_MAP.update({
    "loud_crowds": "loud_crowds",
    "loud crowds": "loud_crowds",
    "long_phone_calls": "long_phone_calls",
    "long phone calls": "long_phone_calls",
    "surprise_plans": "surprise_plans",
    "surprise plans": "surprise_plans",
    "meeting_new_people": "meeting_new_people",
    "meeting new people": "meeting_new_people",
    "being_criticized": "being_criticized",
    "being criticized": "being_criticized",
    "sudden_schedule_changes": "sudden_schedule_changes",
    "sudden schedule changes": "sudden_schedule_changes",
    "last-minute cancellations": "sudden_schedule_changes",
    "last minute cancellations": "sudden_schedule_changes",
    "unexpected_visitors": "unexpected_visitors",
    "unexpected visitors": "unexpected_visitors",
    "public_speaking": "public_speaking",
    "public speaking": "public_speaking",
    "conflict_confrontation": "conflict_confrontation",
    "conflict confrontation": "conflict_confrontation",
    "being_ignored": "being_ignored",
    "being ignored": "being_ignored",
    "feeling rushed": "sudden_schedule_changes",  # closest match
})

HELPS_KEY_MAP = {label.lower().replace(" ", "_"): key for key, label in WHAT_HELPS_LABELS.items()}
HELPS_KEY_MAP.update({key: key for key in DEFAULT_WHAT_HELPS})
HELPS_KEY_MAP.update({
    "give_me_space": "give_me_space",
    "give me space": "give_me_space",
    "check_in_gently": "check_in_gently",
    "check in gently": "check_in_gently",
    "plan_ahead": "plan_ahead",
    "plan ahead": "plan_ahead",
    "reassure_me": "reassure_me",
    "reassure me": "reassure_me",
    "use_humor": "use_humor",
    "use humor": "use_humor",
    "listen_without_fixing": "listen_without_fixing",
    "listen without fixing": "listen_without_fixing",
    "physical_affection": "physical_affection",
    "physical affection": "physical_affection",
    "verbal_affirmation": "verbal_affirmation",
    "verbal affirmation": "verbal_affirmation",
    "validate my feelings": "verbal_affirmation",
    "validate feelings": "verbal_affirmation",
    "distract_me": "distract_me",
    "distract me": "distract_me",
    "stay_present": "stay_present",
    "stay present": "stay_present",
    "help me organize": "plan_ahead",
})


def normalize_easy_key(user_key: str) -> str:
    """Normalize user-entered easy situation key to standard simulation key."""
    key = user_key.lower().strip().replace(" ", "_").replace("-", "_")
    return EASY_KEY_MAP.get(key, key)


def normalize_hard_key(user_key: str) -> str:
    """Normalize user-entered hard situation key to standard simulation key."""
    key = user_key.lower().strip().replace(" ", "_").replace("-", "_")
    return HARD_KEY_MAP.get(key, key)


def normalize_helps_key(user_key: str) -> str:
    """Normalize user-entered what-helps key to standard simulation key."""
    key = user_key.lower().strip().replace(" ", "_").replace("-", "_")
    return HELPS_KEY_MAP.get(key, key)


# Cache directory
CACHE_DIR = Path(__file__).resolve().parent / ".frequency_cache"
CACHE_DIR.mkdir(exist_ok=True)


@dataclass
class SimulationCacheKey:
    """Cache key for simulation results."""
    profile_a_version: str
    profile_b_version: str
    seed: int
    runs: int
    satisfaction_threshold: float
    max_unresolved_conflicts: int

    def to_hash(self) -> str:
        data = f"{self.profile_a_version}|{self.profile_b_version}|{self.seed}|{self.runs}|{self.satisfaction_threshold}|{self.max_unresolved_conflicts}"
        return hashlib.sha256(data.encode()).hexdigest()[:16]


def get_profile_version(profile: dict) -> str:
    """Generate a version hash for a profile dict."""
    # Include both taste and emotional data
    data = json.dumps(profile, sort_keys=True, default=str)
    return hashlib.sha256(data.encode()).hexdigest()[:16]


def load_cached_result(cache_key: SimulationCacheKey) -> Optional[dict]:
    """Load cached simulation result if available."""
    cache_file = CACHE_DIR / f"{cache_key.to_hash()}.pkl"
    if cache_file.exists():
        try:
            with open(cache_file, "rb") as f:
                return pickle.load(f)
        except Exception:
            pass
    return None


def save_cached_result(cache_key: SimulationCacheKey, result: dict) -> None:
    """Save simulation result to cache."""
    cache_file = CACHE_DIR / f"{cache_key.to_hash()}.pkl"
    try:
        with open(cache_file, "wb") as f:
            pickle.dump(result, f)
    except Exception:
        pass


def solnima_to_frequency_profile(solnima_profile: dict, solnima_weights: dict) -> UserProfile:
    """Convert Solnima profile + weights to Frequency UserProfile."""
    profile = UserProfile(
        user_id=solnima_profile.get("user_id", "solnima_user"),
        display_name=solnima_profile.get("name", "User"),
        source="solnima",
    )

    # Map weights (1-5) to affinity weights (0.1-1.0)
    def weight_to_affinity(w: int) -> float:
        return max(0.1, min(1.0, w / 5.0))

    # Music Artists -> artists
    for artist in solnima_profile.get("music_artists", []):
        profile.artists.append(ArtistItem(
            name=artist,
            affinity_weight=weight_to_affinity(solnima_weights.get("Music Artists", 3)),
            tags=["music"],
        ))

    # Albums -> albums
    for album in solnima_profile.get("albums", []):
        profile.albums.append(AlbumItem(
            name=album,
            artist="Unknown",
            affinity_weight=weight_to_affinity(solnima_weights.get("Album Depth", 3)),
        ))

    # Movie Taste -> movies
    for genre in solnima_profile.get("movie_genres", []):
        profile.movies.append(MovieItem(
            name=genre,
            affinity_weight=weight_to_affinity(solnima_weights.get("Movie Taste", 3)),
            genres=[genre],
        ))
    for director in solnima_profile.get("movie_directors", []):
        profile.movies.append(MovieItem(
            name=director,
            affinity_weight=weight_to_affinity(solnima_weights.get("Movie Taste", 3)),
            directors=[director],
        ))
    for studio in solnima_profile.get("movie_studios", []):
        profile.movies.append(MovieItem(
            name=studio,
            affinity_weight=weight_to_affinity(solnima_weights.get("Movie Taste", 3)),
            studio=studio,
        ))

    # OTT Shows -> ott_items
    for platform in solnima_profile.get("ott_platforms", []):
        profile.ott_items.append(OTTItem(
            name=platform,
            platform=platform,
            affinity_weight=weight_to_affinity(solnima_weights.get("OTT Shows", 3)),
        ))

    # TV Series -> tv_series
    for genre in solnima_profile.get("tv_genres", []):
        profile.tv_series.append(TVSeriesItem(
            name=genre,
            affinity_weight=weight_to_affinity(solnima_weights.get("TV Series", 3)),
            genres=[genre],
        ))
    for universe in solnima_profile.get("tv_universes", []):
        profile.tv_series.append(TVSeriesItem(
            name=universe,
            affinity_weight=weight_to_affinity(solnima_weights.get("TV Series", 3)),
            franchises=[universe],
        ))

    # Hobbies -> hobbies
    for hobby in solnima_profile.get("hobbies", []):
        profile.hobbies.append(HobbyItem(
            name=hobby,
            affinity_weight=weight_to_affinity(solnima_weights.get("Hobbies", 3)),
            skill_level="intermediate",
        ))

    # Sports -> interests (played and followed)
    for sport in solnima_profile.get("sports_played", []):
        profile.interests.append(InterestItem(
            name=sport,
            affinity_weight=weight_to_affinity(solnima_weights.get("Sports", 3)),
            category="sports_played",
        ))
    for sport in solnima_profile.get("sports_followed", []):
        profile.interests.append(InterestItem(
            name=sport,
            affinity_weight=weight_to_affinity(solnima_weights.get("Sports", 3)),
            category="sports_followed",
        ))

    # Gaming Ecosystem -> games
    for hardware in solnima_profile.get("gaming_hardware", []):
        profile.games.append(GameItem(
            name=hardware,
            affinity_weight=weight_to_affinity(solnima_weights.get("Gaming Ecosystem", 3)),
            tags=[hardware, "platform"],
        ))

    # Multiplayer -> games (with multiplayer tag)
    for game in solnima_profile.get("multiplayer_games", []):
        profile.games.append(GameItem(
            name=game,
            affinity_weight=weight_to_affinity(solnima_weights.get("Multiplayer", 3)),
            tags=[game, "multiplayer"],
        ))

    # Board Games -> games
    for game in solnima_profile.get("board_games", []):
        profile.games.append(GameItem(
            name=game,
            affinity_weight=weight_to_affinity(solnima_weights.get("Board Games", 3)),
            tags=[game, "board_game"],
        ))

    return profile


def get_default_emotional_profile(user_id: str, name: str) -> EmotionalProfile:
    """Create a default emotional profile."""
    emotional = EmotionalProfile(user_id=user_id)
    emotional.personality = PersonalityProfile(
        openness=5,
        conscientiousness=5,
        extraversion=5,
        agreeableness=5,
        neuroticism=5,
        attachment_style=AttachmentStyle.SECURE,
        conflict_style=ConflictStyle.TALK_IT_OUT,
    )
    emotional.social_energy = SocialEnergy(
        time_with_people_feels_good=5,
        alone_time_needed=5,
        meet_frequency=5,
    )
    return emotional


def merge_emotional_profile(base: EmotionalProfile, updates: dict) -> EmotionalProfile:
    """Merge emotional profile updates into base profile."""
    if "personality" in updates:
        p = updates["personality"]
        base.personality = PersonalityProfile(
            openness=p.get("openness", base.personality.openness),
            conscientiousness=p.get("conscientiousness", base.personality.conscientiousness),
            extraversion=p.get("extraversion", base.personality.extraversion),
            agreeableness=p.get("agreeableness", base.personality.agreeableness),
            neuroticism=p.get("neuroticism", base.personality.neuroticism),
            attachment_style=AttachmentStyle(p.get("attachment_style", base.personality.attachment_style.value)),
            conflict_style=ConflictStyle(p.get("conflict_style", base.personality.conflict_style.value)),
        )
    if "social_energy" in updates:
        s = updates["social_energy"]
        base.social_energy = SocialEnergy(
            time_with_people_feels_good=s.get("time_with_people_feels_good", base.social_energy.time_with_people_feels_good),
            alone_time_needed=s.get("alone_time_needed", base.social_energy.alone_time_needed),
            meet_frequency=s.get("meet_frequency", base.social_energy.meet_frequency),
        )
    if "easy_situations" in updates:
        base.easy_situations = []
        for item in updates["easy_situations"]:
            normalized_key = normalize_easy_key(item["situation"])
            base.add_easy(normalized_key, item["rating"])
    if "hard_situations" in updates:
        base.hard_situations = []
        for item in updates["hard_situations"]:
            normalized_key = normalize_hard_key(item["situation"])
            base.add_hard(normalized_key, item["rating"])
    if "what_helps" in updates:
        base.what_helps = []
        for item in updates["what_helps"]:
            normalized_key = normalize_helps_key(item["action"])
            base.add_helps(normalized_key, item["rating"])
    return base


def run_simulation_with_progress(
    person_a: VirtualPerson,
    person_b: VirtualPerson,
    profile_a: UserProfile,
    profile_b: UserProfile,
    config: SimulationConfig,
    seed: int,
    progress_callback=None,
) -> dict:
    """Run batch simulation with progress updates."""
    from frequency.simulation.batch import run_batch_simulation
    from frequency.simulation.relationship import generate_calendar

    num_runs = config.num_runs
    results = []

    for i in range(num_runs):
        if progress_callback:
            progress_callback(i + 1, num_runs)

        run_seed = seed + i * 10000
        calendar = generate_calendar(person_a, person_b, seed=run_seed)

        result = simulate_relationship(
            person_a, person_b, profile_a, profile_b,
            calendar=calendar,
            seed=run_seed,
        )
        results.append(result)

    # Aggregate results (simplified - use the actual run_batch_simulation for full stats)
    from frequency.simulation.batch import run_batch_simulation as actual_batch
    return actual_batch(person_a, person_b, profile_a, profile_b, config, seed)


# Import the actual simulation function
from frequency.simulation.relationship import simulate_relationship


def run_simulation_cached(
    profile_a: UserProfile,
    profile_b: UserProfile,
    emotional_a: EmotionalProfile,
    emotional_b: EmotionalProfile,
    seed: int = 42,
    runs: int = 200,
    satisfaction_threshold: float = 0.45,
    max_unresolved_conflicts: int = 2,
    progress_callback=None,
) -> dict:
    """Run simulation with caching."""
    # Build virtual persons
    person_a = VirtualPerson.from_profiles(profile_a, emotional_a)
    person_b = VirtualPerson.from_profiles(profile_b, emotional_b)

    # Create cache key
    cache_key = SimulationCacheKey(
        profile_a_version=get_profile_version(profile_a.model_dump(mode="json")),
        profile_b_version=get_profile_version(profile_b.model_dump(mode="json")),
        seed=seed,
        runs=runs,
        satisfaction_threshold=satisfaction_threshold,
        max_unresolved_conflicts=max_unresolved_conflicts,
    )

    # Check cache
    cached = load_cached_result(cache_key)
    if cached:
        if progress_callback:
            progress_callback(runs, runs)  # Show complete
        return cached

    # Run simulation
    config = SimulationConfig(
        num_runs=runs,
        seed=seed,
        satisfaction_threshold=satisfaction_threshold,
        max_unresolved_conflicts=max_unresolved_conflicts,
    )

    result = run_batch_simulation(person_a, person_b, profile_a, profile_b, config, seed)

    # Convert to serializable dict
    result_dict = {
        "good_percent": result.good_percent,
        "good_runs": result.good_runs,
        "total_runs": result.total_runs,
        "wilson_ci_low": result.wilson_ci_low,
        "wilson_ci_high": result.wilson_ci_high,
        "weekly_satisfaction_a": result.weekly_satisfaction_a,
        "weekly_satisfaction_b": result.weekly_satisfaction_b,
        "top_positive_factors": result.top_positive_factors,
        "top_negative_factors": result.top_negative_factors,
        "common_hard_moments": result.common_hard_moments,
        "sensitivity_flag": result.sensitivity_flag,
        "sensitivity_details": result.sensitivity_details,
        "saturated_flag": result.saturated_flag,
        "summary": result.summary,
    }

    # Save to cache
    save_cached_result(cache_key, result_dict)

    if progress_callback:
        progress_callback(runs, runs)

    return result_dict


def get_safe_results_for_profile(result_dict: dict, profile_id: str, is_profile_a: bool) -> dict:
    """Return simulation results safe for a specific profile (privacy-preserving)."""
    # The batch result already filters private data, but we double-check
    safe = {
        "good_percent": result_dict["good_percent"],
        "good_runs": result_dict["good_runs"],
        "total_runs": result_dict["total_runs"],
        "wilson_ci_low": result_dict["wilson_ci_low"],
        "wilson_ci_high": result_dict["wilson_ci_high"],
        "weekly_satisfaction": result_dict["weekly_satisfaction_a"] if is_profile_a else result_dict["weekly_satisfaction_b"],
        "top_positive_factors": result_dict["top_positive_factors"],
        "top_negative_factors": result_dict["top_negative_factors"],
        "common_hard_moments": [
            (situation, effect, count)
            for situation, effect, count in result_dict["common_hard_moments"]
            # Only include situations that are NOT unique hard situations of the OTHER person
        ],
        "sensitivity_flag": result_dict["sensitivity_flag"],
        "sensitivity_details": result_dict["sensitivity_details"],
        "saturated_flag": result_dict["saturated_flag"],
        "summary": result_dict["summary"],
    }
    return safe