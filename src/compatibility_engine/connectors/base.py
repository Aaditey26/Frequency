"""
Base connector interface and shared utilities for all taste data connectors.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
from uuid import uuid4

import httpx
from pydantic import BaseModel, Field

from ..models import (
    AlbumItem,
    ArtistItem,
    BaseItem,
    BookItem,
    GameItem,
    HobbyItem,
    InterestItem,
    MediaType,
    MovieItem,
    OTTItem,
    SongItem,
    TVSeriesItem,
    UserProfile,
    YouTubeChannelItem,
)


@dataclass
class ConnectorResult:
    """Result of a connector operation."""

    success: bool
    profile: UserProfile | None = None
    error: str | None = None
    warnings: list[str] = None
    raw_data: Any = None

    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class BaseTasteConnector(ABC):
    """
    Abstract base class for all taste data connectors.

    Connectors normalize external data sources into our standard UserProfile model.
    """

    def __init__(
        self,
        source_name: str,
        timeout: float = 30.0,
        max_retries: int = 3,
        user_agent: str = "CompatibilityEngine/0.1.0",
    ):
        self.source_name = source_name
        self.timeout = timeout
        self.max_retries = max_retries
        self.user_agent = user_agent
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                headers={"User-Agent": self.user_agent},
                follow_redirects=True,
            )
        return self._client

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    @abstractmethod
    async def fetch_profile(self, user_identifier: str, **kwargs) -> ConnectorResult:
        """
        Fetch and normalize a user profile from the source.

        Args:
            user_identifier: Username, ID, URL, or other identifier for the user
            **kwargs: Source-specific parameters (e.g., API tokens, export file paths)

        Returns:
            ConnectorResult with normalized UserProfile or error
        """
        pass

    @abstractmethod
    def parse_export(self, data: dict[str, Any] | list[Any], **kwargs) -> ConnectorResult:
        """
        Parse a local export file (JSON/CSV) into a UserProfile.

        Args:
            data: Parsed JSON or CSV data
            **kwargs: Additional parsing options

        Returns:
            ConnectorResult with normalized UserProfile or error
        """
        pass

    def create_base_profile(
        self,
        user_id: str,
        display_name: str | None = None,
        source: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> UserProfile:
        """Create a base UserProfile with common fields."""
        return UserProfile(
            user_id=user_id,
            display_name=display_name,
            source=source or self.source_name,
            metadata=metadata or {},
        )

    def _safe_get(self, data: dict, *keys, default=None):
        """Safely navigate nested dict with fallback."""
        current = data
        for key in keys:
            if isinstance(current, dict):
                current = current.get(key, default)
            else:
                return default
        return current if current is not None else default


class ConnectorRegistry:
    """Registry for managing available connectors."""

    def __init__(self):
        self._connectors: dict[str, BaseTasteConnector] = {}

    def register(self, connector: BaseTasteConnector) -> None:
        """Register a connector instance."""
        self._connectors[connector.source_name] = connector

    def get(self, name: str) -> BaseTasteConnector | None:
        """Get a connector by name."""
        return self._connectors.get(name)

    def list_connectors(self) -> list[str]:
        """List registered connector names."""
        return list(self._connectors.keys())

    async def close_all(self) -> None:
        """Close all connector clients."""
        for connector in self._connectors.values():
            await connector.close()


# Global registry instance
connector_registry = ConnectorRegistry()


# --- Item conversion utilities ---


def _filter_none(data: dict[str, Any], keys: list[str]) -> dict[str, Any]:
    """Filter out None values for specified keys."""
    return {k: v for k, v in data.items() if k in keys and v is not None}


def convert_to_game_item(data: dict[str, Any], source: str) -> GameItem:
    """Convert generic dict to GameItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Game"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "platforms": data.get("platforms", []),
        "playtime_hours": data.get("playtime_hours", 0.0),
        "release_year": data.get("release_year"),
        "developer": data.get("developer"),
        "publisher": data.get("publisher"),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return GameItem(**kwargs)


def convert_to_movie_item(data: dict[str, Any], source: str) -> MovieItem:
    """Convert generic dict to MovieItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Movie"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "directors": data.get("directors", []),
        "actors": data.get("actors", []),
        "release_year": data.get("release_year"),
        "runtime_minutes": data.get("runtime_minutes"),
        "rating": data.get("rating"),
        "imdb_id": data.get("imdb_id"),
        "tmdb_id": data.get("tmdb_id"),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return MovieItem(**kwargs)


def convert_to_tv_series_item(data: dict[str, Any], source: str) -> TVSeriesItem:
    """Convert generic dict to TVSeriesItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Series"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "creators": data.get("creators", []),
        "actors": data.get("actors", []),
        "first_air_year": data.get("first_air_year"),
        "last_air_year": data.get("last_air_year"),
        "seasons": data.get("seasons"),
        "episodes": data.get("episodes"),
        "status": data.get("status"),
        "imdb_id": data.get("imdb_id"),
        "tmdb_id": data.get("tmdb_id"),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return TVSeriesItem(**kwargs)


def convert_to_ott_item(data: dict[str, Any], source: str) -> OTTItem:
    """Convert generic dict to OTTItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Item"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "platform": data.get("platform", "Unknown"),
        "content_type": data.get("content_type", "movie"),
        "release_year": data.get("release_year"),
        "seasons": data.get("seasons"),
        "episodes": data.get("episodes"),
        "imdb_id": data.get("imdb_id"),
        "tmdb_id": data.get("tmdb_id"),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return OTTItem(**kwargs)


def convert_to_book_item(data: dict[str, Any], source: str) -> BookItem:
    """Convert generic dict to BookItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Book"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "authors": data.get("authors", []),
        "isbn": data.get("isbn"),
        "isbn13": data.get("isbn13"),
        "publication_year": data.get("publication_year"),
        "publisher": data.get("publisher"),
        "pages": data.get("pages"),
        "language": data.get("language"),
        "goodreads_id": data.get("goodreads_id"),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return BookItem(**kwargs)


def convert_to_youtube_channel_item(data: dict[str, Any], source: str) -> YouTubeChannelItem:
    """Convert generic dict to YouTubeChannelItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Channel"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "channel_id": data.get("channel_id"),
        "handle": data.get("handle"),
        "subscriber_count": data.get("subscriber_count"),
        "video_count": data.get("video_count"),
        "niche": data.get("niche", []),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return YouTubeChannelItem(**kwargs)


def convert_to_artist_item(data: dict[str, Any], source: str) -> ArtistItem:
    """Convert generic dict to ArtistItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Artist"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "musicbrainz_id": data.get("musicbrainz_id"),
        "spotify_id": data.get("spotify_id"),
        "lastfm_url": data.get("lastfm_url"),
        "origin_country": data.get("origin_country"),
        "formed_year": data.get("formed_year"),
        "members": data.get("members", []),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return ArtistItem(**kwargs)


def convert_to_album_item(data: dict[str, Any], source: str) -> AlbumItem:
    """Convert generic dict to AlbumItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Album"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "artist": data.get("artist", "Unknown Artist"),
        "artist_ids": data.get("artist_ids", []),
        "release_year": data.get("release_year"),
        "release_date": data.get("release_date"),
        "total_tracks": data.get("total_tracks"),
        "label": data.get("label"),
        "musicbrainz_id": data.get("musicbrainz_id"),
        "spotify_id": data.get("spotify_id"),
        "album_type": data.get("album_type", "album"),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return AlbumItem(**kwargs)


def convert_to_song_item(data: dict[str, Any], source: str) -> SongItem:
    """Convert generic dict to SongItem."""
    # Handle audio features if present
    audio_features = None
    if "audio_features" in data and data["audio_features"]:
        af_data = data["audio_features"]
        from ..models import AudioFeatures
        audio_features = AudioFeatures(
            tempo=af_data.get("tempo"),
            energy=af_data.get("energy"),
            valence=af_data.get("valence"),
            danceability=af_data.get("danceability"),
            acousticness=af_data.get("acousticness"),
            instrumentalness=af_data.get("instrumentalness"),
            liveness=af_data.get("liveness"),
            speechiness=af_data.get("speechiness"),
            loudness=af_data.get("loudness"),
            key=af_data.get("key"),
            mode=af_data.get("mode"),
            time_signature=af_data.get("time_signature"),
        )

    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Song"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "artists": data.get("artists", []),
        "artist_ids": data.get("artist_ids", []),
        "album": data.get("album"),
        "album_id": data.get("album_id"),
        "isrc": data.get("isrc"),
        "spotify_id": data.get("spotify_id"),
        "musicbrainz_id": data.get("musicbrainz_id"),
        "release_year": data.get("release_year"),
        "release_date": data.get("release_date"),
        "duration_ms": data.get("duration_ms"),
        "track_number": data.get("track_number"),
        "disc_number": data.get("disc_number"),
        "explicit": data.get("explicit", False),
        "popularity": data.get("popularity"),
        "play_count": data.get("play_count", 0),
        "audio_features": audio_features,
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return SongItem(**kwargs)


def convert_to_interest_item(data: dict[str, Any], source: str) -> InterestItem:
    """Convert generic dict to InterestItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Interest"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "category": data.get("category"),
        "intensity": data.get("intensity", "regular"),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return InterestItem(**kwargs)


def convert_to_hobby_item(data: dict[str, Any], source: str) -> HobbyItem:
    """Convert generic dict to HobbyItem."""
    kwargs = {
        "id": data.get("id", str(uuid4())),
        "name": data.get("name", "Unknown Hobby"),
        "tags": data.get("tags", []),
        "genres": data.get("genres", []),
        "affinity": data.get("affinity", "regular"),
        "metadata": {**data.get("metadata", {}), "source": source},
        "category": data.get("category"),
        "intensity": data.get("intensity", "regular"),
        "skill_level": data.get("skill_level", "beginner"),
        "years_practicing": data.get("years_practicing"),
        "equipment": data.get("equipment", []),
    }
    kwargs.update(_filter_none(data, ["affinity_weight"]))
    return HobbyItem(**kwargs)


# Mapping from MediaType to converter functions
ITEM_CONVERTERS: dict[MediaType, callable] = {
    MediaType.GAME: convert_to_game_item,
    MediaType.MOVIE: convert_to_movie_item,
    MediaType.TV_SERIES: convert_to_tv_series_item,
    MediaType.OTT_ITEM: convert_to_ott_item,
    MediaType.BOOK: convert_to_book_item,
    MediaType.YOUTUBE_CHANNEL: convert_to_youtube_channel_item,
    MediaType.ARTIST: convert_to_artist_item,
    MediaType.ALBUM: convert_to_album_item,
    MediaType.SONG: convert_to_song_item,
    MediaType.INTEREST: convert_to_interest_item,
    MediaType.HOBBY: convert_to_hobby_item,
}