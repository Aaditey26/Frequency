"""
Frequency - Emotional & Taste Compatibility Engine

A modular Python library for comparing user taste profiles across multiple domains
(games, movies, TV, books, music, interests, hobbies, YouTube, OTT) and emotional
profiles (personality, attachment style, conflict style, social energy, easy/hard
situations, what helps) to simulate first dates and 90-day relationships.

Features:
- Configurable domain weights with automatic normalization
- Exact/fuzzy entity matching with ID/ISRC support
- Metadata/tag/genre similarity (Jaccard, TF-IDF, cosine)
- Audio feature similarity (tempo, energy, valence, danceability, etc.)
- Affinity/engagement weighting
- Pluggable connectors for music apps and Shelf.im
- CLI for quick comparisons, song leaderboards, and emotional wizard
- Virtual human simulation with mood dynamics
- First date and 90-day relationship simulation
- Batch simulation with statistical analysis
- Privacy-preserving reports
"""

from .config import DEFAULT_CONFIG, EngineConfig, ScoringConfig, create_config
from .models import (
    AffinityLevel,
    AlbumItem,
    ArtistItem,
    AudioFeatures,
    BaseItem,
    BookItem,
    CompatibilityReport,
    DomainScore,
    GameItem,
    HobbyItem,
    InterestItem,
    MatchBreakdown,
    MediaType,
    MovieItem,
    OTTItem,
    SongCompatibilityResult,
    SongItem,
    TVSeriesItem,
    UserProfile,
    YouTubeChannelItem,
)
from .scorer import CompatibilityScorer, compute_compatibility
from .similarity import (
    compute_audio_similarity,
    compute_item_similarity,
    compute_song_similarity,
    cosine_similarity,
    fuzzy_name_match,
    jaccard_similarity,
)

# Connectors
from .connectors import (
    BaseTasteConnector,
    ConnectorResult,
    connector_registry,
    # Music
    MusicConnector,
    music_connector,
    fetch_lastfm_user,
    parse_music_json,
    parse_music_json_data,
    parse_music_csv,
    create_music_fixture,
    # Shelf
    ShelfConnector,
    shelf_connector,
    parse_shelf_export,
    parse_shelf_json,
    create_shelf_fixture,
    fetch_shelf_profile,
)

# Emotional profile
from .emotional import (
    AttachmentStyle,
    ConflictStyle,
    BigFiveTrait,
    PersonalityProfile,
    SocialEnergy,
    SituationRating,
    WhatHelpsRating,
    EmotionalProfile,
    VirtualPerson,
    DEFAULT_EASY_SITUATIONS,
    DEFAULT_HARD_SITUATIONS,
    DEFAULT_WHAT_HELPS,
    EASY_SITUATION_LABELS,
    HARD_SITUATION_LABELS,
    WHAT_HELPS_LABELS,
    EASY_SITUATION_EXAMPLES,
    HARD_SITUATION_EXAMPLES,
    WHAT_HELPS_EXAMPLES,
)

# Simulation
from .simulation import (
    SimulationConfig,
    DEFAULT_SIMULATION_CONFIG,
    create_config as create_sim_config,
    MoodParams,
    mood_step,
    simulate_mood_trajectory,
    compute_event_push,
    update_relationship_state,
    compute_satisfaction,
    wants_to_continue,
    DateMoment,
    DateResult,
    DEFAULT_DATE_MOMENTS,
    simulate_first_date,
    simulate_multiple_dates,
    DayType,
    DayEvent,
    RelationshipResult,
    generate_calendar,
    simulate_relationship,
    run_multiple_simulations,
    BatchResult,
    ConversationStarter,
    wilson_confidence_interval,
    is_run_good,
    aggregate_weekly_satisfaction,
    aggregate_factors,
    generate_conversation_starters,
    run_sensitivity_check,
    run_batch_simulation,
    format_batch_result_for_cli,
)

# Web prototype (Swipe Matcher)
from .web import (
    Database,
    create_database,
    SwipeService,
    create_service,
    seed_demo_users,
    User,
    Profile,
    Swipe,
    Match,
    CompatibilityCacheEntry,
)

__version__ = "0.1.0"

__all__ = [
    # Config
    "DEFAULT_CONFIG",
    "EngineConfig",
    "ScoringConfig",
    "create_config",
    # Models
    "AffinityLevel",
    "AlbumItem",
    "ArtistItem",
    "AudioFeatures",
    "BaseItem",
    "BookItem",
    "CompatibilityReport",
    "DomainScore",
    "GameItem",
    "HobbyItem",
    "InterestItem",
    "MatchBreakdown",
    "MediaType",
    "MovieItem",
    "OTTItem",
    "SongCompatibilityResult",
    "SongItem",
    "TVSeriesItem",
    "UserProfile",
    "YouTubeChannelItem",
    # Scorer
    "CompatibilityScorer",
    "compute_compatibility",
    # Similarity
    "compute_audio_similarity",
    "compute_item_similarity",
    "compute_song_similarity",
    "cosine_similarity",
    "fuzzy_name_match",
    "jaccard_similarity",
    # Connectors
    "BaseTasteConnector",
    "ConnectorResult",
    "connector_registry",
    "MusicConnector",
    "music_connector",
    "fetch_lastfm_user",
    "parse_music_json",
    "parse_music_csv",
    "create_music_fixture",
    "ShelfConnector",
    "shelf_connector",
    "parse_shelf_export",
    "parse_shelf_json",
    "create_shelf_fixture",
    "fetch_shelf_profile",
    # Emotional
    "AttachmentStyle",
    "ConflictStyle",
    "BigFiveTrait",
    "PersonalityProfile",
    "SocialEnergy",
    "SituationRating",
    "WhatHelpsRating",
    "EmotionalProfile",
    "VirtualPerson",
    "DEFAULT_EASY_SITUATIONS",
    "DEFAULT_HARD_SITUATIONS",
    "DEFAULT_WHAT_HELPS",
    "EASY_SITUATION_LABELS",
    "HARD_SITUATION_LABELS",
    "WHAT_HELPS_LABELS",
    "EASY_SITUATION_EXAMPLES",
    "HARD_SITUATION_EXAMPLES",
    "WHAT_HELPS_EXAMPLES",
    # Simulation
    "SimulationConfig",
    "DEFAULT_SIMULATION_CONFIG",
    "create_sim_config",
    "MoodParams",
    "mood_step",
    "simulate_mood_trajectory",
    "compute_event_push",
    "update_relationship_state",
    "compute_satisfaction",
    "wants_to_continue",
    "DateMoment",
    "DateResult",
    "DEFAULT_DATE_MOMENTS",
    "simulate_first_date",
    "simulate_multiple_dates",
    "DayType",
    "DayEvent",
    "RelationshipResult",
    "generate_calendar",
    "simulate_relationship",
    "run_multiple_simulations",
    "BatchResult",
    "ConversationStarter",
    "wilson_confidence_interval",
    "is_run_good",
    "aggregate_weekly_satisfaction",
    "aggregate_factors",
    "generate_conversation_starters",
    "run_sensitivity_check",
    "run_batch_simulation",
    "format_batch_result_for_cli",
    # Web
    "Database",
    "create_database",
    "SwipeService",
    "create_service",
    "seed_demo_users",
    "User",
    "Profile",
    "Swipe",
    "Match",
    "CompatibilityCacheEntry",
]