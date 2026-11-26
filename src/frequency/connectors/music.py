"""
Music app connectors for Spotify, Last.fm, and generic music exports.
"""

from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from .base import BaseTasteConnector, ConnectorResult, connector_registry
from ..models import (
    AlbumItem,
    ArtistItem,
    MediaType,
    SongItem,
    UserProfile,
)


class MusicConnector(BaseTasteConnector):
    """
    Connector for music streaming services and exports.

    Supports:
    - Spotify Web API (via credentials in env vars)
    - Last.fm API (via credentials in env vars)
    - Generic JSON/CSV exports from any music service
    - Local fixture/mock data for testing
    """

    def __init__(self, **kwargs):
        super().__init__(source_name="music", **kwargs)
        # Spotify credentials
        self.spotify_client_id = os.getenv("SPOTIFY_CLIENT_ID")
        self.spotify_client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
        self.spotify_redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI", "http://localhost:8888/callback")

        # Last.fm credentials
        self.lastfm_api_key = os.getenv("LASTFM_API_KEY")
        self.lastfm_shared_secret = os.getenv("LASTFM_SHARED_SECRET")

        # Spotify token cache
        self._spotify_token: str | None = None
        self._spotify_token_expires: float = 0

    async def fetch_profile(self, user_identifier: str, **kwargs) -> ConnectorResult:
        """
        Fetch a music profile from various sources.

        Tries in order:
        1. Last.fm API (if LASTFM_API_KEY is set)
        2. Local JSON export file (if export_file or file_path in kwargs)
        3. Local CSV export file (if csv_file in kwargs)
        4. Returns fixture profile if create_fixture in kwargs
        """
        # Try Last.fm if API key available
        if self.lastfm_api_key:
            result = await self.fetch_lastfm_user(user_identifier)
            if result.success:
                return result

        # Try JSON export file
        export_file = kwargs.get("export_file") or kwargs.get("file_path")
        if export_file:
            return self.parse_json_export(export_file, user_id=user_identifier, **kwargs)

        # Try CSV export file
        csv_file = kwargs.get("csv_file")
        if csv_file:
            return self.parse_csv_export(csv_file, user_id=user_identifier, **kwargs)

        # Create fixture if requested
        if kwargs.get("create_fixture"):
            return self.create_fixture_profile(user_identifier, **kwargs)

        return ConnectorResult(
            success=False,
            error=(
                f"Cannot fetch music profile for '{user_identifier}'. "
                "Provide 'export_file', 'file_path', 'csv_file', or set LASTFM_API_KEY env var. "
                "Or use create_fixture=True for a test profile."
            ),
        )

    # --- Spotify Web API ---

    async def _get_spotify_token(self) -> str | None:
        """Get Spotify access token using client credentials flow."""
        if not self.spotify_client_id or not self.spotify_client_secret:
            return None

        import time
        if self._spotify_token and time.time() < self._spotify_token_expires - 60:
            return self._spotify_token

        try:
            response = await self.client.post(
                "https://accounts.spotify.com/api/token",
                data={"grant_type": "client_credentials"},
                auth=(self.spotify_client_id, self.spotify_client_secret),
            )
            response.raise_for_status()
            data = response.json()
            self._spotify_token = data["access_token"]
            self._spotify_token_expires = time.time() + data["expires_in"]
            return self._spotify_token
        except Exception as e:
            return None

    async def _spotify_get(self, endpoint: str, params: dict | None = None) -> dict | None:
        """Make authenticated request to Spotify API."""
        token = await self._get_spotify_token()
        if not token:
            return None

        try:
            response = await self.client.get(
                f"https://api.spotify.com/v1{endpoint}",
                headers={"Authorization": f"Bearer {token}"},
                params=params,
            )
            if response.status_code == 401:
                # Token expired, force refresh
                self._spotify_token = None
                token = await self._get_spotify_token()
                if token:
                    response = await self.client.get(
                        f"https://api.spotify.com/v1{endpoint}",
                        headers={"Authorization": f"Bearer {token}"},
                        params=params,
                    )
            response.raise_for_status()
            return response.json()
        except Exception:
            return None

    async def fetch_spotify_profile(self, user_id: str) -> ConnectorResult:
        """Fetch user profile from Spotify (requires user auth - placeholder for future)."""
        # Note: Full Spotify user profile requires OAuth user authorization.
        # This is a placeholder for the client credentials flow which only gives app-level access.
        # For real user data, implement OAuth flow and store user tokens.
        return ConnectorResult(
            success=False,
            error="Spotify user profile fetch requires OAuth user authorization. Use parse_export for JSON exports.",
        )

    async def fetch_spotify_top_tracks(self, user_id: str, time_range: str = "medium_term") -> ConnectorResult:
        """Fetch user's top tracks from Spotify (requires user OAuth token)."""
        # Placeholder - requires user OAuth token
        return ConnectorResult(
            success=False,
            error="Requires user OAuth token. Use parse_export with Spotify JSON export.",
        )

    # --- Last.fm API ---

    async def _lastfm_get(self, method: str, params: dict | None = None) -> dict | None:
        """Make request to Last.fm API."""
        if not self.lastfm_api_key:
            return None

        request_params = {
            "method": method,
            "api_key": self.lastfm_api_key,
            "format": "json",
            **(params or {}),
        }

        try:
            response = await self.client.get("https://ws.audioscrobbler.com/2.0/", params=request_params)
            response.raise_for_status()
            data = response.json()
            if "error" in data:
                return None
            return data
        except Exception:
            return None

    async def fetch_lastfm_user(self, username: str) -> ConnectorResult:
        """Fetch user profile from Last.fm."""
        # Get user info
        user_data = await self._lastfm_get("user.getinfo", {"user": username})
        if not user_data or "user" not in user_data:
            return ConnectorResult(success=False, error=f"Last.fm user not found: {username}")

        user_info = user_data["user"]
        profile = self.create_base_profile(
            user_id=username,
            display_name=user_info.get("realname") or username,
            source="lastfm",
            metadata={"lastfm_url": user_info.get("url"), "country": user_info.get("country")},
        )

        # Get top artists
        artists_data = await self._lastfm_get("user.gettopartists", {"user": username, "limit": 100})
        if artists_data and "topartists" in artists_data:
            for artist in artists_data["topartists"]["artist"]:
                profile.artists.append(self._parse_lastfm_artist(artist))

        # Get top tracks
        tracks_data = await self._lastfm_get("user.gettoptracks", {"user": username, "limit": 200})
        if tracks_data and "toptracks" in tracks_data:
            for track in tracks_data["toptracks"]["track"]:
                profile.songs.append(self._parse_lastfm_track(track))

        # Get top albums
        albums_data = await self._lastfm_get("user.gettopalbums", {"user": username, "limit": 100})
        if albums_data and "topalbums" in albums_data:
            for album in albums_data["topalbums"]["album"]:
                profile.albums.append(self._parse_lastfm_album(album))

        return ConnectorResult(success=True, profile=profile)

    def _parse_lastfm_artist(self, data: dict) -> ArtistItem:
        """Parse Last.fm artist data."""
        return ArtistItem(
            id=data.get("mbid") or str(uuid4()),
            name=data.get("name", "Unknown Artist"),
            tags=[tag["name"] for tag in data.get("tags", {}).get("tag", [])] if data.get("tags") else [],
            genres=[],
            affinity="enthusiast" if int(data.get("playcount", 0)) > 100 else "regular",
            affinity_weight=min(1.0, int(data.get("playcount", 0)) / 500),
            metadata={"source": "lastfm", "playcount": data.get("playcount"), "url": data.get("url")},
            musicbrainz_id=data.get("mbid"),
            lastfm_url=data.get("url"),
        )

    def _parse_lastfm_track(self, data: dict) -> SongItem:
        """Parse Last.fm track data."""
        artist_name = data.get("artist", {}).get("name", "Unknown Artist") if isinstance(data.get("artist"), dict) else str(data.get("artist", "Unknown Artist"))

        return SongItem(
            id=data.get("mbid") or str(uuid4()),
            name=data.get("name", "Unknown Track"),
            tags=[tag["name"] for tag in data.get("toptags", {}).get("tag", [])] if data.get("toptags") else [],
            genres=[],
            affinity="enthusiast" if int(data.get("playcount", 0)) > 50 else "regular",
            affinity_weight=min(1.0, int(data.get("playcount", 0)) / 200),
            metadata={"source": "lastfm", "playcount": data.get("playcount"), "url": data.get("url")},
            artists=[artist_name],
            artist_ids=[data.get("artist", {}).get("mbid")] if data.get("artist", {}).get("mbid") else [],
            album=data.get("album", {}).get("name") if isinstance(data.get("album"), dict) else None,
            musicbrainz_id=data.get("mbid"),
            play_count=int(data.get("playcount", 0)),
        )

    def _parse_lastfm_album(self, data: dict) -> AlbumItem:
        """Parse Last.fm album data."""
        artist_name = data.get("artist", {}).get("name", "Unknown Artist") if isinstance(data.get("artist"), dict) else str(data.get("artist", "Unknown Artist"))

        return AlbumItem(
            id=data.get("mbid") or str(uuid4()),
            name=data.get("name", "Unknown Album"),
            tags=[tag["name"] for tag in data.get("toptags", {}).get("tag", [])] if data.get("toptags") else [],
            genres=[],
            affinity="enthusiast" if int(data.get("playcount", 0)) > 30 else "regular",
            affinity_weight=min(1.0, int(data.get("playcount", 0)) / 150),
            metadata={"source": "lastfm", "playcount": data.get("playcount"), "url": data.get("url")},
            artist=artist_name,
            artist_ids=[data.get("artist", {}).get("mbid")] if data.get("artist", {}).get("mbid") else [],
            musicbrainz_id=data.get("mbid"),
        )

    # --- Generic Export Parsing ---

    def parse_export(self, data: dict[str, Any] | list[Any], **kwargs) -> ConnectorResult:
        """
        Parse generic music export data (JSON/CSV) into UserProfile.

        Expected JSON format:
        {
            "user_id": "user123",
            "display_name": "Music Lover",
            "source": "spotify_export",
            "artists": [...],
            "albums": [...],
            "tracks": [...],  # or "songs"
        }

        Expected CSV format: columns matching SongItem/ArtistItem/AlbumItem fields
        """
        try:
            if isinstance(data, list):
                # Assume list of tracks
                return self._parse_track_list(data, **kwargs)

            if not isinstance(data, dict):
                return ConnectorResult(success=False, error="Export data must be dict or list")

            # Extract profile info
            user_id = data.get("user_id") or data.get("id") or str(uuid4())
            display_name = data.get("display_name") or data.get("name") or user_id
            source = data.get("source") or "music_export"

            profile = self.create_base_profile(user_id, display_name, source, data.get("metadata"))

            # Parse artists
            for artist_data in data.get("artists", []):
                profile.artists.append(self._parse_generic_artist(artist_data, source))

            # Parse albums
            for album_data in data.get("albums", []):
                profile.albums.append(self._parse_generic_album(album_data, source))

            # Parse tracks/songs
            tracks = data.get("tracks") or data.get("songs") or []
            for track_data in tracks:
                profile.songs.append(self._parse_generic_track(track_data, source))

            return ConnectorResult(success=True, profile=profile)

        except Exception as e:
            return ConnectorResult(success=False, error=f"Failed to parse export: {e}")

    def _parse_track_list(self, tracks: list[dict], **kwargs) -> ConnectorResult:
        """Parse a simple list of tracks."""
        user_id = kwargs.get("user_id", "imported_tracks")
        display_name = kwargs.get("display_name", "Imported Tracks")
        source = kwargs.get("source", "track_list")

        profile = self.create_base_profile(user_id, display_name, source)

        for track_data in tracks:
            profile.songs.append(self._parse_generic_track(track_data, source))

        return ConnectorResult(success=True, profile=profile)

    def _parse_generic_artist(self, data: dict, source: str) -> ArtistItem:
        """Parse generic artist data."""
        kwargs = {
            "id": data.get("id") or data.get("artist_id") or str(uuid4()),
            "name": data.get("name") or data.get("artist_name") or "Unknown Artist",
            "tags": data.get("tags", []),
            "genres": data.get("genres", []),
            "affinity": data.get("affinity", "regular"),
            "metadata": {**data.get("metadata", {}), "source": source},
            "musicbrainz_id": data.get("musicbrainz_id") or data.get("mbid"),
            "spotify_id": data.get("spotify_id"),
            "lastfm_url": data.get("lastfm_url"),
            "origin_country": data.get("origin_country"),
            "formed_year": data.get("formed_year"),
            "members": data.get("members", []),
        }
        if data.get("affinity_weight") is not None:
            kwargs["affinity_weight"] = data.get("affinity_weight")
        return ArtistItem(**kwargs)

    def _parse_generic_album(self, data: dict, source: str) -> AlbumItem:
        """Parse generic album data."""
        kwargs = {
            "id": data.get("id") or data.get("album_id") or str(uuid4()),
            "name": data.get("name") or data.get("album_name") or "Unknown Album",
            "tags": data.get("tags", []),
            "genres": data.get("genres", []),
            "affinity": data.get("affinity", "regular"),
            "metadata": {**data.get("metadata", {}), "source": source},
            "artist": data.get("artist") or data.get("artist_name") or "Unknown Artist",
            "artist_ids": data.get("artist_ids", []),
            "release_year": data.get("release_year"),
            "release_date": data.get("release_date"),
            "total_tracks": data.get("total_tracks"),
            "label": data.get("label"),
            "musicbrainz_id": data.get("musicbrainz_id") or data.get("mbid"),
            "spotify_id": data.get("spotify_id"),
            "album_type": data.get("album_type", "album"),
        }
        if data.get("affinity_weight") is not None:
            kwargs["affinity_weight"] = data.get("affinity_weight")
        return AlbumItem(**kwargs)

    def _parse_generic_track(self, data: dict, source: str) -> SongItem:
        """Parse generic track/song data."""
        # Handle audio features
        audio_features = None
        if "audio_features" in data and data["audio_features"]:
            af = data["audio_features"]
            from ..models import AudioFeatures
            audio_features = AudioFeatures(
                tempo=af.get("tempo"),
                energy=af.get("energy"),
                valence=af.get("valence"),
                danceability=af.get("danceability"),
                acousticness=af.get("acousticness"),
                instrumentalness=af.get("instrumentalness"),
                liveness=af.get("liveness"),
                speechiness=af.get("speechiness"),
                loudness=af.get("loudness"),
                key=af.get("key"),
                mode=af.get("mode"),
                time_signature=af.get("time_signature"),
            )

        kwargs = {
            "id": data.get("id") or data.get("track_id") or data.get("isrc") or str(uuid4()),
            "name": data.get("name") or data.get("track_name") or "Unknown Track",
            "tags": data.get("tags", []),
            "genres": data.get("genres", []),
            "affinity": data.get("affinity", "regular"),
            "metadata": {**data.get("metadata", {}), "source": source},
            "artists": data.get("artists") or data.get("artist_names") or [data.get("artist", "Unknown Artist")],
            "artist_ids": data.get("artist_ids", []),
            "album": data.get("album") or data.get("album_name"),
            "album_id": data.get("album_id"),
            "isrc": data.get("isrc"),
            "spotify_id": data.get("spotify_id"),
            "musicbrainz_id": data.get("musicbrainz_id") or data.get("mbid"),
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
        if data.get("affinity_weight") is not None:
            kwargs["affinity_weight"] = data.get("affinity_weight")
        return SongItem(**kwargs)

    def parse_csv_export(self, file_path: str | Path, **kwargs) -> ConnectorResult:
        """Parse CSV export file."""
        try:
            tracks = []
            with open(file_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    # Convert string values to appropriate types
                    track = {}
                    for key, value in row.items():
                        if key in ("play_count", "popularity", "duration_ms", "track_number", "release_year"):
                            try:
                                track[key] = int(value) if value else 0
                            except ValueError:
                                track[key] = 0
                        elif key in ("affinity_weight",):
                            try:
                                track[key] = float(value) if value else None
                            except ValueError:
                                track[key] = None
                        elif key in ("explicit",):
                            track[key] = value.lower() in ("true", "1", "yes")
                        elif key in ("artists", "artist_ids", "tags", "genres"):
                            track[key] = [v.strip() for v in value.split(";") if v.strip()] if value else []
                        elif key == "audio_features":
                            try:
                                track[key] = json.loads(value) if value else None
                            except json.JSONDecodeError:
                                track[key] = None
                        else:
                            track[key] = value
                    tracks.append(track)

            return self._parse_track_list(tracks, **kwargs)

        except Exception as e:
            return ConnectorResult(success=False, error=f"Failed to parse CSV: {e}")

    def parse_json_export(self, file_path: str | Path, **kwargs) -> ConnectorResult:
        """Parse JSON export file."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return self.parse_export(data, **kwargs)
        except Exception as e:
            return ConnectorResult(success=False, error=f"Failed to parse JSON: {e}")

    # --- Fixture/Mock Data for Testing ---

    def create_fixture_profile(self, user_id: str = "fixture_user", **kwargs) -> ConnectorResult:
        """Create a realistic fixture profile for testing."""
        profile = self.create_base_profile(
            user_id=user_id,
            display_name=kwargs.get("display_name", "Test User"),
            source="fixture",
        )

        # Add sample artists
        artists_data = [
            {"name": "Radiohead", "genres": ["alternative rock", "art rock", "electronic"], "playcount": 500},
            {"name": "Pink Floyd", "genres": ["progressive rock", "psychedelic rock"], "playcount": 400},
            {"name": "Björk", "genres": ["experimental", "electronic", "art pop"], "playcount": 300},
            {"name": "Aphex Twin", "genres": ["ambient", "idm", "electronic"], "playcount": 250},
            {"name": "Portishead", "genres": ["trip hop", "electronic", "downtempo"], "playcount": 200},
        ]
        for a in artists_data:
            profile.artists.append(ArtistItem(
                id=str(uuid4()),
                name=a["name"],
                genres=a["genres"],
                tags=a["genres"],
                affinity="enthusiast",
                affinity_weight=0.8,
                metadata={"source": "fixture", "playcount": a["playcount"]},
            ))

        # Add sample albums
        albums_data = [
            {"name": "OK Computer", "artist": "Radiohead", "year": 1997, "genres": ["alternative rock"]},
            {"name": "The Dark Side of the Moon", "artist": "Pink Floyd", "year": 1973, "genres": ["progressive rock"]},
            {"name": "Homogenic", "artist": "Björk", "year": 1997, "genres": ["electronic", "art pop"]},
            {"name": "Selected Ambient Works 85-92", "artist": "Aphex Twin", "year": 1992, "genres": ["ambient", "idm"]},
            {"name": "Dummy", "artist": "Portishead", "year": 1994, "genres": ["trip hop"]},
        ]
        for a in albums_data:
            profile.albums.append(AlbumItem(
                id=str(uuid4()),
                name=a["name"],
                artist=a["artist"],
                genres=a["genres"],
                tags=a["genres"],
                release_year=a["year"],
                affinity="enthusiast",
                affinity_weight=0.85,
                metadata={"source": "fixture"},
            ))

        # Add sample tracks with audio features and IDs for exact matching
        tracks_data = [
            {"name": "Paranoid Android", "artist": "Radiohead", "album": "OK Computer", "year": 1997,
             "genres": ["alternative rock"], "isrc": "GBUM71501078", "spotify_id": "6v7vJxC5QwRlKx2mF2XxrW",
             "audio": {"tempo": 84, "energy": 0.7, "valence": 0.3, "danceability": 0.4}},
            {"name": "Karma Police", "artist": "Radiohead", "album": "OK Computer", "year": 1997,
             "genres": ["alternative rock"], "isrc": "GBUM71501081", "spotify_id": "3CIRif6ZA53f6upFzVtIix",
             "audio": {"tempo": 76, "energy": 0.5, "valence": 0.4, "danceability": 0.3}},
            {"name": "Time", "artist": "Pink Floyd", "album": "The Dark Side of the Moon", "year": 1973,
             "genres": ["progressive rock"], "isrc": "GBAAA7300012", "spotify_id": "4Rm9E9gW3K1qfJ1gkzYzJZ",
             "audio": {"tempo": 68, "energy": 0.6, "valence": 0.4, "danceability": 0.2}},
            {"name": "Jóga", "artist": "Björk", "album": "Homogenic", "year": 1997,
             "genres": ["electronic", "art pop"], "isrc": "GBBKS9700001", "spotify_id": "1mea3bSkSGXuIRvn2qzXrM",
             "audio": {"tempo": 100, "energy": 0.8, "valence": 0.6, "danceability": 0.5}},
            {"name": "Xtal", "artist": "Aphex Twin", "album": "Selected Ambient Works 85-92", "year": 1992,
             "genres": ["ambient"], "isrc": "GBWBU9200001", "spotify_id": "6nXW8LZcQmBzQ5jK1GvJqK",
             "audio": {"tempo": 120, "energy": 0.3, "valence": 0.7, "danceability": 0.4}},
            {"name": "Sour Times", "artist": "Portishead", "album": "Dummy", "year": 1994,
             "genres": ["trip hop"], "isrc": "GBUM79400001", "spotify_id": "7EOHnd4H5xGv9qK1JZ2XrL",
             "audio": {"tempo": 88, "energy": 0.4, "valence": 0.3, "danceability": 0.5}},
        ]
        for t in tracks_data:
            from ..models import AudioFeatures
            audio = t.pop("audio")
            profile.songs.append(SongItem(
                id=str(uuid4()),
                name=t["name"],
                artists=[t["artist"]],
                album=t["album"],
                genres=t["genres"],
                tags=t["genres"],
                release_year=t["year"],
                affinity="enthusiast",
                affinity_weight=0.9,
                play_count=100,
                metadata={"source": "fixture"},
                audio_features=AudioFeatures(**audio),
            ))

        return ConnectorResult(success=True, profile=profile)


# Register the connector
music_connector = MusicConnector()
connector_registry.register(music_connector)


# Convenience functions
async def fetch_lastfm_user(username: str) -> ConnectorResult:
    """Fetch user profile from Last.fm."""
    return await music_connector.fetch_lastfm_user(username)


def parse_music_json(file_path: str | Path, **kwargs) -> ConnectorResult:
    """Parse JSON music export file."""
    return music_connector.parse_json_export(file_path, **kwargs)


def parse_music_json_data(data: dict | list, **kwargs) -> ConnectorResult:
    """Parse JSON music export data (dict or list)."""
    return music_connector.parse_export(data, **kwargs)


def parse_music_csv(file_path: str | Path, **kwargs) -> ConnectorResult:
    """Parse CSV music export."""
    return music_connector.parse_csv_export(file_path, **kwargs)


def create_music_fixture(user_id: str = "fixture_user", **kwargs) -> ConnectorResult:
    """Create fixture music profile."""
    return music_connector.create_fixture_profile(user_id, **kwargs)