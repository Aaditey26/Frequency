"""
Shelf.im connector for importing taste data from Shelf.

Shelf (https://www.shelf.im/) is a taste profile platform that aggregates
music, books, shows, movies, games, and connected platforms.

Since Shelf does not publish a standard open third-party developer SDK/API,
this connector provides:
1. A structured JSON/export/profile-payload importer for Shelf items
2. An extensible HTTP/fetch adapter with configurable headers/auth/user-agent,
   timeout, retry/error handling for future API integration
3. Clear comments marking where live endpoints or authenticated exports can be wired in
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from .base import BaseTasteConnector, ConnectorResult, connector_registry
from ..models import (
    AlbumItem,
    ArtistItem,
    BookItem,
    GameItem,
    MediaType,
    MovieItem,
    OTTItem,
    SongItem,
    TVSeriesItem,
    UserProfile,
    YouTubeChannelItem,
)


class ShelfConnector(BaseTasteConnector):
    """
    Connector for Shelf.im taste profiles.

    Shelf organizes taste into categories: Music, Books, Shows, Movies, Games,
    and connected platforms (Spotify, Goodreads, Steam, etc.).

    This connector supports:
    - Parsing Shelf JSON export files
    - Extensible HTTP adapter for future API integration
    - Mock/fixture data for testing
    """

    # Shelf category mappings to our MediaType
    SHELF_CATEGORY_MAP = {
        "music": MediaType.SONG,
        "artists": MediaType.ARTIST,
        "albums": MediaType.ALBUM,
        "books": MediaType.BOOK,
        "shows": MediaType.TV_SERIES,  # TV series on Shelf
        "movies": MediaType.MOVIE,
        "games": MediaType.GAME,
        "youtube": MediaType.YOUTUBE_CHANNEL,
        # Platform-specific categories (when connected)
        "spotify": MediaType.SONG,
        "goodreads": MediaType.BOOK,
        "steam": MediaType.GAME,
        "letterboxd": MediaType.MOVIE,
        "trakt": MediaType.TV_SERIES,
        "lastfm": MediaType.ARTIST,
    }

    def __init__(
        self,
        base_url: str = "https://www.shelf.im",
        api_version: str = "v1",
        timeout: float = 30.0,
        max_retries: int = 3,
        **kwargs,
    ):
        super().__init__(source_name="shelf", timeout=timeout, max_retries=max_retries, **kwargs)
        self.base_url = base_url.rstrip("/")
        self.api_version = api_version
        self.api_base = f"{self.base_url}/api/{api_version}"

        # Auth configuration (for future API access)
        self.api_key = os.getenv("SHELF_API_KEY")
        self.access_token = os.getenv("SHELF_ACCESS_TOKEN")
        self.user_agent = kwargs.get("user_agent", "CompatibilityEngine/0.1.0 (+https://github.com/compatibility-engine)")

        # Retry configuration
        self._retry_config = {
            "stop": stop_after_attempt(max_retries),
            "wait": wait_exponential(multiplier=1, min=1, max=10),
            "retry": retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError, httpx.HTTPStatusError)),
        }

    # --- HTTP Adapter for Future API Integration ---

    def _get_auth_headers(self) -> dict[str, str]:
        """Get authentication headers for API requests."""
        headers = {"User-Agent": self.user_agent, "Accept": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        if self.access_token:
            headers["Authorization"] = f"Bearer {self.access_token}"
        return headers

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.ConnectError)),
    )
    async def _api_get(self, endpoint: str, params: dict | None = None) -> dict | None:
        """
        Make authenticated GET request to Shelf API.

        NOTE: This is a placeholder for future Shelf API integration.
        Shelf does not currently publish a public third-party API.
        When/if they do, wire the actual endpoints here.

        Expected endpoints (speculative):
        - GET /users/{username}/profile
        - GET /users/{username}/items?category=music
        - GET /users/{username}/export
        """
        url = f"{self.api_base}{endpoint}"
        try:
            response = await self.client.get(
                url,
                headers=self._get_auth_headers(),
                params=params,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return None
            if e.response.status_code == 401:
                raise Exception("Authentication failed - check SHELF_API_KEY or SHELF_ACCESS_TOKEN")
            raise
        except Exception:
            return None

    async def fetch_profile_via_api(self, username: str) -> ConnectorResult:
        """
        Fetch user profile via Shelf API (when available).

        This method is a template for future API integration.
        Currently returns a structured error indicating API is not available.
        """
        # TODO: When Shelf publishes an API, implement:
        # 1. GET /users/{username}/profile -> basic info
        # 2. GET /users/{username}/items?category=all -> all taste items
        # 3. Handle pagination, rate limits, etc.

        return ConnectorResult(
            success=False,
            error=(
                "Shelf API not available. Shelf (https://www.shelf.im/) does not currently "
                "publish a public third-party developer API. Use parse_export() with a "
                "manually exported JSON file from Shelf, or create_fixture_profile() for testing."
            ),
            warnings=[
                "This connector is ready for API integration when Shelf publishes one.",
                "Set SHELF_API_KEY or SHELF_ACCESS_TOKEN env vars for authenticated requests.",
            ],
        )

    async def fetch_profile(self, user_identifier: str, **kwargs) -> ConnectorResult:
        """
        Fetch a Shelf profile.

        Since no public API exists, this attempts API fetch first (will fail gracefully),
        then falls back to parsing a local export file if provided in kwargs.
        """
        # Try API first (will fail with clear message)
        api_result = await self.fetch_profile_via_api(user_identifier)
        if api_result.success:
            return api_result

        # Check if export file provided
        export_file = kwargs.get("export_file") or kwargs.get("file_path")
        if export_file:
            return self.parse_export_file(export_file, user_id=user_identifier)

        # Return the API error with guidance
        return ConnectorResult(
            success=False,
            error=(
                f"Cannot fetch Shelf profile for '{user_identifier}': no public API available. "
                "Provide 'export_file' or 'file_path' in kwargs to parse a local JSON export."
            ),
            warnings=api_result.warnings,
        )

    # --- Export File Parsing ---

    def parse_export(self, data: dict[str, Any] | list[Any], **kwargs) -> ConnectorResult:
        """Parse Shelf export JSON data into UserProfile."""
        try:
            if isinstance(data, list):
                # Assume it's a flat list of items
                return self._parse_item_list(data, kwargs.get("user_id", "shelf_user"))

            if not isinstance(data, dict):
                return ConnectorResult(success=False, error="Export data must be dict or list")

            # Handle different export formats
            if "profile" in data and "items" in data:
                # Structured export: {profile: {...}, items: [...]}
                return self._parse_structured_export(data, **kwargs)
            elif "user" in data and "collections" in data:
                # Alternative format
                return self._parse_alternative_export(data, **kwargs)
            else:
                # Assume flat profile with collections
                return self._parse_flat_export(data, **kwargs)

        except Exception as e:
            return ConnectorResult(success=False, error=f"Failed to parse Shelf export: {e}")

    def parse_export_file(self, file_path: str | Path, **kwargs) -> ConnectorResult:
        """Parse Shelf export from JSON file."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return self.parse_export(data, **kwargs)
        except json.JSONDecodeError as e:
            return ConnectorResult(success=False, error=f"Invalid JSON in export file: {e}")
        except Exception as e:
            return ConnectorResult(success=False, error=f"Failed to read export file: {e}")

    def _parse_structured_export(self, data: dict, **kwargs) -> ConnectorResult:
        """Parse structured export with profile and items sections."""
        profile_data = data.get("profile", {})
        items = data.get("items", [])

        user_id = kwargs.get("user_id") or profile_data.get("id") or profile_data.get("username") or "shelf_user"
        display_name = profile_data.get("display_name") or profile_data.get("name") or user_id

        profile = self.create_base_profile(
            user_id=user_id,
            display_name=display_name,
            source="shelf",
            metadata={
                "shelf_url": profile_data.get("url"),
                "bio": profile_data.get("bio"),
                "avatar": profile_data.get("avatar"),
                "connected_platforms": profile_data.get("connected_platforms", []),
            },
        )

        for item in items:
            self._add_item_to_profile(profile, item)

        return ConnectorResult(success=True, profile=profile)

    def _parse_alternative_export(self, data: dict, **kwargs) -> ConnectorResult:
        """Parse alternative export format with user and collections."""
        user_data = data.get("user", {})
        collections = data.get("collections", {})

        user_id = kwargs.get("user_id") or user_data.get("id") or user_data.get("username") or "shelf_user"
        display_name = user_data.get("display_name") or user_data.get("name") or user_id

        profile = self.create_base_profile(
            user_id=user_id,
            display_name=display_name,
            source="shelf",
            metadata={"connected_platforms": user_data.get("connected_platforms", [])},
        )

        # Collections is a dict mapping category -> list of items
        for category, items in collections.items():
            for item in items:
                item["_shelf_category"] = category
                self._add_item_to_profile(profile, item)

        return ConnectorResult(success=True, profile=profile)

    def _parse_flat_export(self, data: dict, **kwargs) -> ConnectorResult:
        """Parse flat export where collections are top-level keys."""
        user_id = kwargs.get("user_id") or data.get("id") or data.get("username") or "shelf_user"
        display_name = data.get("display_name") or data.get("name") or user_id

        profile = self.create_base_profile(
            user_id=user_id,
            display_name=display_name,
            source="shelf",
            metadata={k: v for k, v in data.items() if k not in self.SHELF_CATEGORY_MAP},
        )

        for category, items in data.items():
            if category in self.SHELF_CATEGORY_MAP and isinstance(items, list):
                for item in items:
                    item["_shelf_category"] = category
                    self._add_item_to_profile(profile, item)

        return ConnectorResult(success=True, profile=profile)

    def _parse_item_list(self, items: list[dict], user_id: str) -> ConnectorResult:
        """Parse a flat list of items."""
        profile = self.create_base_profile(user_id=user_id, source="shelf")
        for item in items:
            self._add_item_to_profile(profile, item)
        return ConnectorResult(success=True, profile=profile)

    def _add_item_to_profile(self, profile: UserProfile, item: dict) -> None:
        """Route item to appropriate profile collection based on category."""
        category = item.get("_shelf_category") or item.get("category") or item.get("type")
        media_type = self.SHELF_CATEGORY_MAP.get(category)

        if not media_type:
            # Try to infer from item structure
            media_type = self._infer_media_type(item)

        if not media_type:
            return  # Skip unknown items

        # Convert and add to profile
        converter = self._get_converter(media_type)
        if converter:
            profile_item = converter(item, "shelf")
            # Map MediaType to profile attribute names (some are not just pluralized)
            attr_map = {
                MediaType.GAME: "games",
                MediaType.MOVIE: "movies",
                MediaType.TV_SERIES: "tv_series",
                MediaType.OTT_ITEM: "ott_items",
                MediaType.BOOK: "books",
                MediaType.YOUTUBE_CHANNEL: "youtube_channels",
                MediaType.ARTIST: "artists",
                MediaType.ALBUM: "albums",
                MediaType.SONG: "songs",
                MediaType.INTEREST: "interests",
                MediaType.HOBBY: "hobbies",
            }
            attr_name = attr_map.get(media_type)
            if attr_name:
                getattr(profile, attr_name).append(profile_item)

    def _infer_media_type(self, item: dict) -> MediaType | None:
        """Infer media type from item fields."""
        # Check for distinctive fields
        if "isbn" in item or "authors" in item:
            return MediaType.BOOK
        if "isrc" in item or "artists" in item:
            return MediaType.SONG
        if "artist" in item and "total_tracks" in item:
            return MediaType.ALBUM
        if "platform" in item and "content_type" in item:
            return MediaType.OTT_ITEM
        if "channel_id" in item or "handle" in item:
            return MediaType.YOUTUBE_CHANNEL
        if "playtime_hours" in item:
            return MediaType.GAME
        if "seasons" in item and "episodes" in item:
            return MediaType.TV_SERIES
        if "runtime_minutes" in item:
            return MediaType.MOVIE
        if "musicbrainz_id" in item or "spotify_id" in item:
            return MediaType.ARTIST
        return None

    def _get_converter(self, media_type: MediaType):
        """Get converter function for media type."""
        from .base import ITEM_CONVERTERS
        return ITEM_CONVERTERS.get(media_type)

    # --- Fixture/Mock Data for Testing ---

    def create_fixture_profile(self, user_id: str = "shelf_fixture", **kwargs) -> ConnectorResult:
        """Create a realistic Shelf fixture profile for testing."""
        profile = self.create_base_profile(
            user_id=user_id,
            display_name=kwargs.get("display_name", "Shelf User"),
            source="shelf",
            metadata={"connected_platforms": ["spotify", "goodreads", "steam"]},
        )

        # Music (from Spotify connection)
        music_items = [
            {
                "name": "Paranoid Android",
                "artist": "Radiohead",
                "album": "OK Computer",
                "genres": ["alternative rock", "art rock"],
                "tags": ["90s", "masterpiece"],
                "release_year": 1997,
                "isrc": "GBUM71501078",
                "spotify_id": "6v7vJxC5QwRlKx2mF2XxrW",
                "affinity": "obsessed",
                "_shelf_category": "music",
            },
            {
                "name": "Karma Police",
                "artist": "Radiohead",
                "album": "OK Computer",
                "genres": ["alternative rock"],
                "tags": ["classic", "melancholic"],
                "release_year": 1997,
                "isrc": "GBUM71501081",
                "spotify_id": "3CIRif6ZA53f6upFzVtIix",
                "affinity": "enthusiast",
                "_shelf_category": "music",
            },
            {
                "name": "Jóga",
                "artist": "Björk",
                "album": "Homogenic",
                "genres": ["electronic", "art pop", "experimental"],
                "tags": ["icelandic", "strings", "beats"],
                "release_year": 1997,
                "isrc": "GBBKS9700001",
                "spotify_id": "1mea3bSkSGXuIRvn2qzXrM",
                "affinity": "enthusiast",
                "_shelf_category": "music",
            },
        ]
        for item in music_items:
            self._add_item_to_profile(profile, item)

        # Artists
        artists = [
            {"name": "Radiohead", "genres": ["alternative rock", "art rock", "electronic"], "affinity": "obsessed", "_shelf_category": "artists"},
            {"name": "Björk", "genres": ["electronic", "art pop", "experimental", "avant-garde"], "affinity": "enthusiast", "_shelf_category": "artists"},
            {"name": "Aphex Twin", "genres": ["ambient", "idm", "electronic", "experimental"], "affinity": "regular", "_shelf_category": "artists"},
            {"name": "Portishead", "genres": ["trip hop", "electronic", "downtempo"], "affinity": "enthusiast", "_shelf_category": "artists"},
        ]
        for item in artists:
            self._add_item_to_profile(profile, item)

        # Albums
        albums = [
            {"name": "OK Computer", "artist": "Radiohead", "release_year": 1997, "genres": ["alternative rock"], "affinity": "obsessed", "_shelf_category": "albums"},
            {"name": "Kid A", "artist": "Radiohead", "release_year": 2000, "genres": ["electronic", "experimental"], "affinity": "enthusiast", "_shelf_category": "albums"},
            {"name": "Homogenic", "artist": "Björk", "release_year": 1997, "genres": ["electronic", "art pop"], "affinity": "enthusiast", "_shelf_category": "albums"},
            {"name": "Dummy", "artist": "Portishead", "release_year": 1994, "genres": ["trip hop"], "affinity": "regular", "_shelf_category": "albums"},
        ]
        for item in albums:
            self._add_item_to_profile(profile, item)

        # Books (from Goodreads connection)
        books = [
            {"name": "Neuromancer", "authors": ["William Gibson"], "genres": ["cyberpunk", "sci-fi"], "publication_year": 1984, "rating": 5, "affinity": "obsessed", "_shelf_category": "books"},
            {"name": "Snow Crash", "authors": ["Neal Stephenson"], "genres": ["cyberpunk", "postmodern"], "publication_year": 1992, "rating": 5, "affinity": "enthusiast", "_shelf_category": "books"},
            {"name": "The Left Hand of Darkness", "authors": ["Ursula K. Le Guin"], "genres": ["sci-fi", "feminist"], "publication_year": 1969, "rating": 4, "affinity": "regular", "_shelf_category": "books"},
            {"name": "Dune", "authors": ["Frank Herbert"], "genres": ["sci-fi", "epic"], "publication_year": 1965, "rating": 5, "affinity": "enthusiast", "_shelf_category": "books"},
        ]
        for item in books:
            self._add_item_to_profile(profile, item)

        # Movies (from Letterboxd connection)
        movies = [
            {"name": "Blade Runner", "directors": ["Ridley Scott"], "genres": ["sci-fi", "noir", "cyberpunk"], "release_year": 1982, "rating": 5, "affinity": "obsessed", "_shelf_category": "movies"},
            {"name": "The Matrix", "directors": ["Lana Wachowski", "Lilly Wachowski"], "genres": ["sci-fi", "action", "cyberpunk"], "release_year": 1999, "rating": 5, "affinity": "enthusiast", "_shelf_category": "movies"},
            {"name": "Her", "directors": ["Spike Jonze"], "genres": ["sci-fi", "romance", "drama"], "release_year": 2013, "rating": 5, "affinity": "enthusiast", "_shelf_category": "movies"},
            {"name": "Ex Machina", "directors": ["Alex Garland"], "genres": ["sci-fi", "thriller", "ai"], "release_year": 2014, "rating": 4, "affinity": "regular", "_shelf_category": "movies"},
        ]
        for item in movies:
            self._add_item_to_profile(profile, item)

        # TV Shows (from Trakt connection)
        shows = [
            {"name": "Black Mirror", "creators": ["Charlie Brooker"], "genres": ["sci-fi", "anthology", "dystopian"], "first_air_year": 2011, "seasons": 6, "affinity": "obsessed", "_shelf_category": "shows"},
            {"name": "Westworld", "creators": ["Jonathan Nolan", "Lisa Joy"], "genres": ["sci-fi", "western", "ai"], "first_air_year": 2016, "seasons": 4, "affinity": "enthusiast", "_shelf_category": "shows"},
            {"name": "Severance", "creators": ["Dan Erickson"], "genres": ["sci-fi", "thriller", "mystery"], "first_air_year": 2022, "seasons": 2, "affinity": "enthusiast", "_shelf_category": "shows"},
        ]
        for item in shows:
            self._add_item_to_profile(profile, item)

        # Games (from Steam connection)
        games = [
            {"name": "Deus Ex", "genres": ["cyberpunk", "rpg", "immersive sim"], "release_year": 2000, "playtime_hours": 50, "affinity": "obsessed", "_shelf_category": "games"},
            {"name": "Disco Elysium", "genres": ["rpg", "detective", "philosophical"], "release_year": 2019, "playtime_hours": 40, "affinity": "enthusiast", "_shelf_category": "games"},
            {"name": "Cyberpunk 2077", "genres": ["cyberpunk", "rpg", "open world"], "release_year": 2020, "playtime_hours": 80, "affinity": "regular", "_shelf_category": "games"},
        ]
        for item in games:
            self._add_item_to_profile(profile, item)

        return ConnectorResult(success=True, profile=profile)


# Register the connector
shelf_connector = ShelfConnector()
connector_registry.register(shelf_connector)


# Convenience functions
def parse_shelf_export(file_path: str | Path, **kwargs) -> ConnectorResult:
    """Parse Shelf JSON export file."""
    return shelf_connector.parse_export_file(file_path, **kwargs)


def parse_shelf_json(data: dict | list, **kwargs) -> ConnectorResult:
    """Parse Shelf JSON data directly."""
    return shelf_connector.parse_export(data, **kwargs)


def create_shelf_fixture(user_id: str = "shelf_fixture", **kwargs) -> ConnectorResult:
    """Create fixture Shelf profile."""
    return shelf_connector.create_fixture_profile(user_id, **kwargs)


async def fetch_shelf_profile(username: str, **kwargs) -> ConnectorResult:
    """Fetch Shelf profile (attempts API, falls back to export file)."""
    return await shelf_connector.fetch_profile(username, **kwargs)