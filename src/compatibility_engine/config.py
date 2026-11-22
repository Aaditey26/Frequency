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

    # Exact match bonus (when IDs or normalized names match exactly)
    exact_match_score: float = 100.0

    # Fuzzy name match threshold (0-1) for considering names "similar enough"
    fuzzy_name_threshold: float = 0.85

    # Fuzzy match score range
    fuzzy_match_min_score: float = 60.0
    fuzzy_match_max_score: float = 90.0

    # Tag/genre overlap weights (Jaccard similarity contribution)
    tag_overlap_weight: float = 0.35
    genre_overlap_weight: float = 0.35

    # Audio feature similarity weight (when available)
    audio_similarity_weight: float = 0.30

    # Artist/album overlap bonuses
    shared_artist_bonus: float = 15.0
    shared_album_bonus: float = 10.0

    # Affinity weighting
    affinity_weight_factor: float = 0.4  # How much affinity weights influence score

    # Minimum items for reliable scoring
    min_items_for_scoring: int = 1

    # Song-specific config
    song_per_item_weight: float = 0.5  # Weight for per-song rating vs pairwise
    song_audio_feature_threshold: float = 0.5  # Min audio similarity to count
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
                "exact_match_score": self.scoring.exact_match_score,
                "fuzzy_name_threshold": self.scoring.fuzzy_name_threshold,
                "tag_overlap_weight": self.scoring.tag_overlap_weight,
                "genre_overlap_weight": self.scoring.genre_overlap_weight,
                "audio_similarity_weight": self.scoring.audio_similarity_weight,
                "shared_artist_bonus": self.scoring.shared_artist_bonus,
                "shared_album_bonus": self.scoring.shared_album_bonus,
                "affinity_weight_factor": self.scoring.affinity_weight_factor,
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