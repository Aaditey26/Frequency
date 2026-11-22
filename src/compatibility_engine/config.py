"""
Configuration for the compatibility engine including domain weights and scoring parameters.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import MediaType


# Default domain weights - these are normalized at runtime based on available data
DEFAULT_DOMAIN_WEIGHTS: dict[MediaType, float] = {
    MediaType.GAME: 0.08,
    MediaType.MOVIE: 0.10,
    MediaType.TV_SERIES: 0.10,
    MediaType.OTT_ITEM: 0.07,
    MediaType.BOOK: 0.08,
    MediaType.YOUTUBE_CHANNEL: 0.05,
    MediaType.ARTIST: 0.12,
    MediaType.ALBUM: 0.08,
    MediaType.SONG: 0.15,
    MediaType.INTEREST: 0.07,
    MediaType.HOBBY: 0.05,
}


# Scoring parameters
@dataclass(frozen=True)
class ScoringConfig:
    """Configuration for similarity scoring algorithms."""

    # --- Entity Resolution ---
    # Fuzzy name match threshold (0-1) for considering names "similar enough"
    fuzzy_name_threshold: float = 0.90

    # Whether to block fuzzy matches that differ only by sequel numbers (e.g., "Fallout 3" vs "Fallout 4")
    block_sequel_fuzzy_match: bool = True

    # --- Domain Score Composition ---
    # Weight for entity-level Jaccard vs tag cosine similarity
    # S = alpha * J + (1 - alpha) * C
    domain_alpha: float = 0.7

    # --- Tag Similarity (IDF-weighted cosine) ---
    # Smoothing parameter for IDF computation (add-k smoothing)
    idf_smoothing: float = 1.0

    # Minimum number of items to consider tag similarity reliable
    min_items_for_tags: int = 2

    # --- Small-Sample Confidence ---
    # Confidence parameter: conf = n_union / (n_union + k)
    # Default k=3 means 3 items gives 50% confidence
    confidence_k: float = 3.0

    # Prior score for small-sample adjustment (0-100)
    confidence_prior: float = 50.0

    # --- Affinity Weighting ---
    # Default affinity weight when not specified (0-1)
    default_affinity_weight: float = 0.5

    # --- Legacy/Compatibility Fields (deprecated but kept for compatibility) ---
    exact_match_score: float = 100.0
    fuzzy_match_min_score: float = 60.0
    fuzzy_match_max_score: float = 90.0
    tag_overlap_weight: float = 0.35
    genre_overlap_weight: float = 0.35
    audio_similarity_weight: float = 0.30
    shared_artist_bonus: float = 15.0
    shared_album_bonus: float = 10.0
    affinity_weight_factor: float = 0.4
    max_non_exact_score: float = 85.0
    min_items_for_scoring: int = 1
    song_per_item_weight: float = 0.5
    song_audio_feature_threshold: float = 0.5
    song_genre_weight: float = 0.4
    song_artist_weight: float = 0.35
    song_album_weight: float = 0.15
    song_audio_weight: float = 0.10


@dataclass
class EngineConfig:
    """Main configuration for the compatibility engine."""

    domain_weights: dict[MediaType, float] = field(
        default_factory=lambda: DEFAULT_DOMAIN_WEIGHTS.copy()
    )
    scoring: ScoringConfig = field(default_factory=ScoringConfig)
    normalize_weights: bool = True
    ignore_empty_categories: bool = True
    min_shared_for_domain_score: int = 1

    def get_normalized_weights(
        self, available_a: set[MediaType], available_b: set[MediaType]
    ) -> dict[MediaType, float]:
        """
        Normalize weights based on categories both users have data for.
        If a category is empty for either user, its weight is redistributed.
        """
        # Categories both users have
        shared_categories = available_a & available_b

        if not shared_categories:
            return {}

        if not self.normalize_weights:
            return {k: v for k, v in self.domain_weights.items() if k in shared_categories}

        # Sum weights for shared categories
        total_weight = sum(self.domain_weights.get(cat, 0.0) for cat in shared_categories)

        if total_weight == 0:
            # Equal distribution if no weights defined
            return {cat: 1.0 / len(shared_categories) for cat in shared_categories}

        # Normalize
        return {
            cat: self.domain_weights.get(cat, 0.0) / total_weight for cat in shared_categories
        }

    def update_domain_weight(self, domain: MediaType, weight: float) -> None:
        """Update weight for a specific domain."""
        self.domain_weights[domain] = max(0.0, min(1.0, weight))

    def to_dict(self) -> dict[str, Any]:
        """Serialize config for report metadata."""
        return {
            "domain_weights": {k.value: v for k, v in self.domain_weights.items()},
            "scoring": {
                # New principled algorithm parameters
                "fuzzy_name_threshold": self.scoring.fuzzy_name_threshold,
                "domain_alpha": self.scoring.domain_alpha,
                "idf_smoothing": self.scoring.idf_smoothing,
                "min_items_for_tags": self.scoring.min_items_for_tags,
                "confidence_k": self.scoring.confidence_k,
                "confidence_prior": self.scoring.confidence_prior,
                "default_affinity_weight": self.scoring.default_affinity_weight,
                # Legacy fields (deprecated)
                "exact_match_score": self.scoring.exact_match_score,
                "fuzzy_match_min_score": self.scoring.fuzzy_match_min_score,
                "fuzzy_match_max_score": self.scoring.fuzzy_match_max_score,
                "tag_overlap_weight": self.scoring.tag_overlap_weight,
                "genre_overlap_weight": self.scoring.genre_overlap_weight,
                "audio_similarity_weight": self.scoring.audio_similarity_weight,
                "shared_artist_bonus": self.scoring.shared_artist_bonus,
                "shared_album_bonus": self.scoring.shared_album_bonus,
                "affinity_weight_factor": self.scoring.affinity_weight_factor,
                "max_non_exact_score": self.scoring.max_non_exact_score,
            },
            "normalize_weights": self.normalize_weights,
            "ignore_empty_categories": self.ignore_empty_categories,
        }


# Global default config instance
DEFAULT_CONFIG = EngineConfig()


def create_config(
    domain_weights: dict[MediaType, float] | None = None,
    scoring: ScoringConfig | None = None,
    **kwargs,
) -> EngineConfig:
    """Factory function to create a custom config."""
    config = EngineConfig(**kwargs)
    if domain_weights:
        config.domain_weights.update(domain_weights)
    if scoring:
        config.scoring = scoring
    return config