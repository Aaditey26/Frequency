"""
Core data models for the Multi-Domain Taste & Song Compatibility Engine.
Uses Pydantic v2 for validation and type safety.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MediaType(str, Enum):
    """Types of media content across all domains."""

    GAME = "game"
    MOVIE = "movie"
    TV_SERIES = "tv_series"
    OTT_ITEM = "ott_item"
    BOOK = "book"
    YOUTUBE_CHANNEL = "youtube_channel"
    ARTIST = "artist"
    ALBUM = "album"
    SONG = "song"
    INTEREST = "interest"
    HOBBY = "hobby"


class AffinityLevel(str, Enum):
    """Standardized affinity/engagement levels."""

    CASUAL = "casual"
    REGULAR = "regular"
    ENTHUSIAST = "enthusiast"
    OBSESSED = "obsessed"


AFFINITY_WEIGHTS = {
    AffinityLevel.CASUAL: 0.25,
    AffinityLevel.REGULAR: 0.5,
    AffinityLevel.ENTHUSIAST: 0.75,
    AffinityLevel.OBSESSED: 1.0,
}


class BaseItem(BaseModel):
    """Base model for all taste items with common fields."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    tags: list[str] = Field(default_factory=list)
    genres: list[str] = Field(default_factory=list)
    affinity: AffinityLevel = AffinityLevel.REGULAR
    affinity_weight: float = Field(default=0.5, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    @model_validator(mode="after")
    def _set_affinity_weight(self) -> BaseItem:
        """Auto-set affinity_weight from affinity if not explicitly provided."""
        # Only auto-set if affinity_weight is the default (0.5) and affinity is not REGULAR
        # This is a heuristic - in practice, users should set affinity_weight explicitly
        if self.affinity_weight == 0.5 and self.affinity != AffinityLevel.REGULAR:
            self.affinity_weight = AFFINITY_WEIGHTS.get(self.affinity, 0.5)
        return self

    def normalized_name(self) -> str:
        """Return normalized name for fuzzy matching."""
        return self.name.lower().strip()

    def all_tags(self) -> set[str]:
        """Get all tags and genres as a unified set."""
        return set(t.lower().strip() for t in self.tags + self.genres if t.strip())


class GameItem(BaseItem):
    """Video game entry."""

    platforms: list[str] = Field(default_factory=list)
    playtime_hours: float = Field(default=0.0, ge=0.0)
    release_year: int | None = None
    developer: str | None = None
    publisher: str | None = None


class MovieItem(BaseItem):
    """Movie entry."""

    directors: list[str] = Field(default_factory=list)
    actors: list[str] = Field(default_factory=list)
    release_year: int | None = None
    runtime_minutes: int | None = None
    rating: float | None = Field(default=None, ge=0.0, le=10.0)
    imdb_id: str | None = None
    tmdb_id: str | None = None


class TVSeriesItem(BaseItem):
    """TV Series entry."""

    creators: list[str] = Field(default_factory=list)
    actors: list[str] = Field(default_factory=list)
    first_air_year: int | None = None
    last_air_year: int | None = None
    seasons: int | None = None
    episodes: int | None = None
    status: str | None = None  # e.g., "ended", "continuing"
    imdb_id: str | None = None
    tmdb_id: str | None = None


class OTTItem(BaseItem):
    """OTT Platform show/item entry."""

    platform: str  # e.g., "Netflix", "Disney+", "Prime Video", "Hulu"
    content_type: Literal["movie", "series", "documentary", "special"] = "movie"
    release_year: int | None = None
    seasons: int | None = None
    episodes: int | None = None
    imdb_id: str | None = None
    tmdb_id: str | None = None


class BookItem(BaseItem):
    """Book entry."""

    authors: list[str] = Field(default_factory=list)
    isbn: str | None = None
    isbn13: str | None = None
    publication_year: int | None = None
    publisher: str | None = None
    pages: int | None = None
    language: str | None = None
    goodreads_id: str | None = None


class YouTubeChannelItem(BaseItem):
    """YouTube channel entry."""

    channel_id: str | None = None
    handle: str | None = None  # e.g., "@channelname"
    subscriber_count: int | None = None
    video_count: int | None = None
    niche: list[str] = Field(default_factory=list)  # e.g., ["tech", "reviews", "gaming"]


class ArtistItem(BaseItem):
    """Music artist entry."""

    musicbrainz_id: str | None = None
    spotify_id: str | None = None
    lastfm_url: str | None = None
    origin_country: str | None = None
    formed_year: int | None = None
    members: list[str] = Field(default_factory=list)


class AlbumItem(BaseItem):
    """Music album entry."""

    artist: str  # Primary artist name
    artist_ids: list[str] = Field(default_factory=list)  # IDs for artist matching
    release_year: int | None = None
    release_date: str | None = None  # ISO format if available
    total_tracks: int | None = None
    label: str | None = None
    musicbrainz_id: str | None = None
    spotify_id: str | None = None
    album_type: Literal["album", "single", "ep", "compilation", "live"] = "album"


class AudioFeatures(BaseModel):
    """Audio features for song-level compatibility (Spotify-style)."""

    tempo: float | None = Field(default=None, ge=0.0)  # BPM
    energy: float | None = Field(default=None, ge=0.0, le=1.0)
    valence: float | None = Field(default=None, ge=0.0, le=1.0)
    danceability: float | None = Field(default=None, ge=0.0, le=1.0)
    acousticness: float | None = Field(default=None, ge=0.0, le=1.0)
    instrumentalness: float | None = Field(default=None, ge=0.0, le=1.0)
    liveness: float | None = Field(default=None, ge=0.0, le=1.0)
    speechiness: float | None = Field(default=None, ge=0.0, le=1.0)
    loudness: float | None = Field(default=None, le=0.0)  # dB, typically negative
    key: int | None = Field(default=None, ge=0, le=11)  # Pitch class (0-11)
    mode: int | None = Field(default=None, ge=0, le=1)  # 0=minor, 1=major
    time_signature: int | None = Field(default=None, ge=3, le=7)

    def to_vector(self) -> list[float]:
        """Convert to normalized feature vector for similarity computation."""
        features = [
            self.tempo / 200.0 if self.tempo else 0.5,  # Normalize tempo ~0-200 BPM
            self.energy or 0.5,
            self.valence or 0.5,
            self.danceability or 0.5,
            self.acousticness or 0.5,
            self.instrumentalness or 0.5,
            self.liveness or 0.5,
            self.speechiness or 0.5,
            (self.loudness + 60) / 60 if self.loudness else 0.5,  # Normalize -60 to 0 dB
            (self.key / 11) if self.key is not None else 0.5,
            self.mode if self.mode is not None else 0.5,
            (self.time_signature - 3) / 4 if self.time_signature else 0.5,
        ]
        return features

    def has_features(self) -> bool:
        """Check if any meaningful audio features are present."""
        return any(
            v is not None
            for v in [
                self.tempo,
                self.energy,
                self.valence,
                self.danceability,
                self.acousticness,
                self.instrumentalness,
                self.liveness,
                self.speechiness,
                self.loudness,
                self.key,
                self.mode,
                self.time_signature,
            ]
        )


class SongItem(BaseItem):
    """Music song/track entry."""

    artists: list[str] = Field(default_factory=list)  # Artist names
    artist_ids: list[str] = Field(default_factory=list)  # IDs for matching
    album: str | None = None
    album_id: str | None = None
    isrc: str | None = None  # International Standard Recording Code
    spotify_id: str | None = None
    musicbrainz_id: str | None = None
    release_year: int | None = None
    release_date: str | None = None
    duration_ms: int | None = Field(default=None, ge=0)
    track_number: int | None = None
    disc_number: int | None = None
    explicit: bool = False
    popularity: int | None = Field(default=None, ge=0, le=100)
    play_count: int = Field(default=0, ge=0)
    audio_features: AudioFeatures | None = None

    @model_validator(mode="after")
    def _ensure_artist_in_tags(self) -> SongItem:
        """Add primary artist to tags for better matching."""
        if self.artists and self.artists[0] not in self.tags:
            self.tags.append(self.artists[0])
        return self


class InterestItem(BaseItem):
    """General interest/hobby entry."""

    category: str | None = None  # e.g., "technology", "sports", "arts"
    intensity: AffinityLevel = AffinityLevel.REGULAR


class HobbyItem(InterestItem):
    """Hobby entry (extends interest with hobby-specific fields)."""

    skill_level: Literal["beginner", "intermediate", "advanced", "expert"] = "beginner"
    years_practicing: float | None = Field(default=None, ge=0.0)
    equipment: list[str] = Field(default_factory=list)


# Type union for all item types
TasteItem = Annotated[
    GameItem
    | MovieItem
    | TVSeriesItem
    | OTTItem
    | BookItem
    | YouTubeChannelItem
    | ArtistItem
    | AlbumItem
    | SongItem
    | InterestItem
    | HobbyItem,
    Field(discriminator="type"),
]


class UserProfile(BaseModel):
    """Complete user taste profile across all domains."""

    user_id: str
    display_name: str | None = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    source: str | None = None  # e.g., "spotify", "lastfm", "shelf", "manual"

    # Media collections
    games: list[GameItem] = Field(default_factory=list)
    movies: list[MovieItem] = Field(default_factory=list)
    tv_series: list[TVSeriesItem] = Field(default_factory=list)
    ott_items: list[OTTItem] = Field(default_factory=list)
    books: list[BookItem] = Field(default_factory=list)
    youtube_channels: list[YouTubeChannelItem] = Field(default_factory=list)
    artists: list[ArtistItem] = Field(default_factory=list)
    albums: list[AlbumItem] = Field(default_factory=list)
    songs: list[SongItem] = Field(default_factory=list)
    interests: list[InterestItem] = Field(default_factory=list)
    hobbies: list[HobbyItem] = Field(default_factory=list)

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict)

    def get_items_by_type(self, media_type: MediaType) -> list[BaseItem]:
        """Get all items of a specific media type."""
        mapping = {
            MediaType.GAME: self.games,
            MediaType.MOVIE: self.movies,
            MediaType.TV_SERIES: self.tv_series,
            MediaType.OTT_ITEM: self.ott_items,
            MediaType.BOOK: self.books,
            MediaType.YOUTUBE_CHANNEL: self.youtube_channels,
            MediaType.ARTIST: self.artists,
            MediaType.ALBUM: self.albums,
            MediaType.SONG: self.songs,
            MediaType.INTEREST: self.interests,
            MediaType.HOBBY: self.hobbies,
        }
        return mapping.get(media_type, [])

    def all_items(self) -> list[BaseItem]:
        """Get all items across all categories as a flat list."""
        return (
            self.games
            + self.movies
            + self.tv_series
            + self.ott_items
            + self.books
            + self.youtube_channels
            + self.artists
            + self.albums
            + self.songs
            + self.interests
            + self.hobbies
        )

    def non_empty_categories(self) -> list[MediaType]:
        """Return list of categories that have at least one item."""
        return [
            mt
            for mt in MediaType
            if len(self.get_items_by_type(mt)) > 0
        ]

    def total_affinity_weight(self, media_type: MediaType) -> float:
        """Sum of affinity weights for a category."""
        return sum(item.affinity_weight for item in self.get_items_by_type(media_type))


class MatchBreakdown(BaseModel):
    """Detailed breakdown of a compatibility match."""

    exact_match: bool = False
    fuzzy_match: bool = False
    shared_ids: list[str] = Field(default_factory=list)
    shared_names: list[str] = Field(default_factory=list)
    tag_overlap: float = Field(default=0.0, ge=0.0, le=1.0)  # Jaccard similarity
    genre_overlap: float = Field(default=0.0, ge=0.0, le=1.0)
    audio_similarity: float | None = Field(default=None, ge=0.0, le=1.0)
    artist_overlap: bool = False
    album_overlap: bool = False
    affinity_bonus: float = Field(default=0.0, ge=0.0, le=1.0)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(exclude_none=True)


class SongCompatibilityResult(BaseModel):
    """Result of song-level compatibility analysis."""

    model_config = ConfigDict(arbitrary_types_allowed=True, from_attributes=True)

    song_a: Any  # SongItem instance - use Any to avoid re-validation
    song_b: Any = None  # SongItem | None for per-song rating
    compatibility_score: float = Field(ge=0.0, le=100.0)
    match_breakdown: MatchBreakdown
    reason: str
    rank: int | None = None

    def is_pairwise(self) -> bool:
        """Check if this is a pairwise song comparison."""
        return self.song_b is not None


class DomainScore(BaseModel):
    """Compatibility score for a single domain/category."""

    domain: MediaType
    score: float = Field(ge=0.0, le=100.0)
    weight: float = Field(ge=0.0, le=1.0)
    weighted_score: float = Field(ge=0.0, le=100.0)
    shared_count: int = 0
    total_a: int = 0
    total_b: int = 0
    top_shared_items: list[str] = Field(default_factory=list)
    distinctive_a: list[str] = Field(default_factory=list)  # Unique to user A
    distinctive_b: list[str] = Field(default_factory=list)  # Unique to user B
    # New fields for principled algorithm
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)  # Small-sample confidence
    adjusted_score: float = Field(default=0.0, ge=0.0, le=100.0)  # Confidence-adjusted score
    entity_jaccard: float = Field(default=0.0, ge=0.0, le=1.0)  # Weighted Jaccard on entities
    tag_cosine: float = Field(default=0.0, ge=0.0, le=1.0)  # IDF-weighted tag cosine similarity
    n_union: int = Field(default=0, ge=0)  # Union size for confidence computation


class CompatibilityReport(BaseModel):
    """Full compatibility report between two users."""

    user_a_id: str
    user_b_id: str
    user_a_name: str | None = None
    user_b_name: str | None = None
    computed_at: datetime = Field(default_factory=datetime.now)

    overall_score: float = Field(ge=0.0, le=100.0)
    domain_scores: list[DomainScore] = Field(default_factory=list)

    # Song-specific results
    song_compatibility_results: list[SongCompatibilityResult] = Field(
        default_factory=list
    )
    top_song_pairs: list[SongCompatibilityResult] = Field(default_factory=list)
    per_song_ratings_a: list[SongCompatibilityResult] = Field(
        default_factory=list
    )  # User A songs rated against B's taste
    per_song_ratings_b: list[SongCompatibilityResult] = Field(
        default_factory=list
    )  # User B songs rated against A's taste

    # Summary insights
    top_shared_items: list[str] = Field(default_factory=list)
    complementary_items_a: list[str] = Field(default_factory=list)  # A has, B doesn't
    complementary_items_b: list[str] = Field(default_factory=list)  # B has, A doesn't
    shared_categories: list[MediaType] = Field(default_factory=list)

    # Metadata
    config_used: dict[str, Any] = Field(default_factory=dict)
    notes: list[str] = Field(default_factory=list)

    def get_domain_score(self, domain: MediaType) -> DomainScore | None:
        """Get score for a specific domain."""
        for ds in self.domain_scores:
            if ds.domain == domain:
                return ds
        return None

    def to_summary_dict(self) -> dict[str, Any]:
        """Convert to a summary dictionary for CLI/JSON output."""
        return {
            "user_a": self.user_a_name or self.user_a_id,
            "user_b": self.user_b_name or self.user_b_id,
            "overall_score": round(self.overall_score, 1),
            "domains": {
                ds.domain.value: {
                    "score": round(ds.score, 1),
                    "adjusted_score": round(ds.adjusted_score, 1),
                    "confidence": round(ds.confidence, 2),
                    "weight": round(ds.weight, 3),
                    "weighted_score": round(ds.weighted_score, 1),
                    "shared": ds.shared_count,
                    "entity_jaccard": round(ds.entity_jaccard, 3),
                    "tag_cosine": round(ds.tag_cosine, 3),
                    "n_union": ds.n_union,
                }
                for ds in self.domain_scores
            },
            "top_shared": self.top_shared_items[:10],
            "top_song_pairs": [
                {
                    "song_a": r.song_a.name,
                    "artist_a": r.song_a.artists[0] if r.song_a.artists else "Unknown",
                    "song_b": r.song_b.name if r.song_b else "N/A",
                    "artist_b": r.song_b.artists[0] if r.song_b and r.song_b.artists else "N/A",
                    "score": round(r.compatibility_score, 1),
                    "reason": r.reason,
                }
                for r in self.top_song_pairs[:10]
            ],
            "computed_at": self.computed_at.isoformat(),
        }