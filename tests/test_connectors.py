"""
Unit tests for connectors.
"""

from __future__ import annotations

import json
import pytest
from pathlib import Path

from compatibility_engine.connectors import (
    create_music_fixture,
    create_shelf_fixture,
    parse_music_json,
    parse_music_json_data,
    parse_shelf_json,
)
from compatibility_engine.models import MediaType, UserProfile


class TestMusicConnector:
    def test_create_fixture_profile(self):
        result = create_music_fixture("test_user")

        assert result.success is True
        assert result.profile is not None
        profile = result.profile

        assert profile.user_id == "test_user"
        assert profile.source == "fixture"
        assert len(profile.artists) > 0
        assert len(profile.albums) > 0
        assert len(profile.songs) > 0

        # Check that songs have audio features
        songs_with_features = [s for s in profile.songs if s.audio_features and s.audio_features.has_features()]
        assert len(songs_with_features) > 0

    def test_fixture_has_all_categories(self):
        result = create_music_fixture("test_user")
        profile = result.profile

        # Music fixture should have artists, albums, songs
        assert MediaType.ARTIST in profile.non_empty_categories()
        assert MediaType.ALBUM in profile.non_empty_categories()
        assert MediaType.SONG in profile.non_empty_categories()

    def test_parse_music_json_export(self):
        # Create a sample export
        export_data = {
            "user_id": "export_user",
            "display_name": "Export User",
            "source": "spotify_export",
            "artists": [
                {
                    "name": "Test Artist",
                    "genres": ["rock"],
                    "affinity": "enthusiast",
                    "spotify_id": "spotify123",
                }
            ],
            "albums": [
                {
                    "name": "Test Album",
                    "artist": "Test Artist",
                    "release_year": 2020,
                    "genres": ["rock"],
                    "affinity": "regular",
                }
            ],
            "tracks": [
                {
                    "name": "Test Track",
                    "artists": ["Test Artist"],
                    "album": "Test Album",
                    "genres": ["rock"],
                    "isrc": "USRC12345678",
                    "affinity": "enthusiast",
                    "play_count": 100,
                }
            ],
        }

        result = parse_music_json_data(export_data)

        assert result.success is True
        profile = result.profile
        assert profile.user_id == "export_user"
        assert len(profile.artists) == 1
        assert len(profile.albums) == 1
        assert len(profile.songs) == 1

        # Check ISRC preserved
        assert profile.songs[0].isrc == "USRC12345678"
        assert profile.artists[0].spotify_id == "spotify123"

    def test_parse_track_list(self):
        tracks = [
            {
                "name": "Track 1",
                "artists": ["Artist 1"],
                "genres": ["rock"],
            },
            {
                "name": "Track 2",
                "artists": ["Artist 2"],
                "genres": ["pop"],
            },
        ]

        from compatibility_engine.connectors.music import MusicConnector
        connector = MusicConnector()
        result = connector._parse_track_list(tracks, user_id="list_user")

        assert result.success is True
        assert len(result.profile.songs) == 2


class TestShelfConnector:
    def test_create_fixture_profile(self):
        result = create_shelf_fixture("shelf_user")

        assert result.success is True
        profile = result.profile

        assert profile.user_id == "shelf_user"
        assert profile.source == "shelf"
        assert "spotify" in profile.metadata.get("connected_platforms", [])
        assert "goodreads" in profile.metadata.get("connected_platforms", [])
        assert "steam" in profile.metadata.get("connected_platforms", [])

    def test_fixture_has_all_shelf_categories(self):
        result = create_shelf_fixture("shelf_user")
        profile = result.profile

        # Shelf fixture should have items across all categories
        expected_categories = {
            MediaType.SONG,
            MediaType.ARTIST,
            MediaType.ALBUM,
            MediaType.BOOK,
            MediaType.MOVIE,
            MediaType.TV_SERIES,
            MediaType.GAME,
        }

        for cat in expected_categories:
            assert cat in profile.non_empty_categories(), f"Missing category: {cat}"

    def test_parse_shelf_structured_export(self):
        export_data = {
            "profile": {
                "id": "shelf123",
                "display_name": "Shelf User",
                "url": "https://shelf.im/shelf123",
                "connected_platforms": ["spotify", "goodreads"],
            },
            "items": [
                {
                    "name": "Neuromancer",
                    "authors": ["William Gibson"],
                    "genres": ["cyberpunk", "sci-fi"],
                    "publication_year": 1984,
                    "affinity": "obsessed",
                    "_shelf_category": "books",
                },
                {
                    "name": "Blade Runner",
                    "directors": ["Ridley Scott"],
                    "genres": ["sci-fi", "cyberpunk"],
                    "release_year": 1982,
                    "affinity": "enthusiast",
                    "_shelf_category": "movies",
                },
                {
                    "name": "OK Computer",
                    "artist": "Radiohead",
                    "album": "OK Computer",
                    "genres": ["alternative rock"],
                    "release_year": 1997,
                    "affinity": "obsessed",
                    "_shelf_category": "music",
                },
            ],
        }

        result = parse_shelf_json(export_data)

        assert result.success is True
        profile = result.profile
        assert profile.user_id == "shelf123"
        assert profile.display_name == "Shelf User"
        assert len(profile.books) == 1
        assert len(profile.movies) == 1
        assert len(profile.songs) == 1

    def test_parse_shelf_flat_export(self):
        export_data = {
            "id": "flat_user",
            "display_name": "Flat User",
            "books": [
                {"name": "Book 1", "authors": ["Author 1"], "genres": ["fiction"], "affinity": "regular"}
            ],
            "movies": [
                {"name": "Movie 1", "directors": ["Director 1"], "genres": ["action"], "release_year": 2020, "affinity": "enthusiast"}
            ],
            "music": [
                {"name": "Song 1", "artist": "Artist 1", "album": "Album 1", "genres": ["rock"], "affinity": "obsessed"}
            ],
        }

        result = parse_shelf_json(export_data)

        assert result.success is True
        profile = result.profile
        assert len(profile.books) == 1
        assert len(profile.movies) == 1
        assert len(profile.songs) == 1

    def test_parse_shelf_alternative_export(self):
        export_data = {
            "user": {
                "id": "alt_user",
                "display_name": "Alt User",
            },
            "collections": {
                "games": [
                    {"name": "Game 1", "genres": ["rpg"], "release_year": 2020, "affinity": "enthusiast"}
                ],
                "shows": [
                    {"name": "Show 1", "creators": ["Creator 1"], "genres": ["sci-fi"], "first_air_year": 2020, "affinity": "regular"}
                ],
            },
        }

        result = parse_shelf_json(export_data)

        assert result.success is True
        profile = result.profile
        assert len(profile.games) == 1
        assert len(profile.tv_series) == 1

    def test_category_inference(self):
        """Test that items without explicit category are inferred."""
        from compatibility_engine.connectors.shelf import ShelfConnector
        connector = ShelfConnector()

        # Item with ISBN -> book
        book_item = {"name": "Test Book", "isbn": "1234567890", "authors": ["Author"]}
        assert connector._infer_media_type(book_item) == MediaType.BOOK

        # Item with ISRC -> song
        song_item = {"name": "Test Song", "isrc": "USRC12345678", "artists": ["Artist"]}
        assert connector._infer_media_type(song_item) == MediaType.SONG

        # Item with artist + total_tracks -> album
        album_item = {"name": "Test Album", "artist": "Artist", "total_tracks": 10}
        assert connector._infer_media_type(album_item) == MediaType.ALBUM

        # Item with platform -> OTT
        ott_item = {"name": "Show", "platform": "Netflix", "content_type": "series"}
        assert connector._infer_media_type(ott_item) == MediaType.OTT_ITEM

        # Item with playtime_hours -> game
        game_item = {"name": "Game", "playtime_hours": 50}
        assert connector._infer_media_type(game_item) == MediaType.GAME


class TestConnectorIntegration:
    def test_music_and_shelf_fixtures_compatible(self):
        """Test that fixtures from both connectors can be compared."""
        music_result = create_music_fixture("music_user")
        shelf_result = create_shelf_fixture("shelf_user")

        assert music_result.success
        assert shelf_result.success

        # Both should have songs
        assert MediaType.SONG in music_result.profile.non_empty_categories()
        assert MediaType.SONG in shelf_result.profile.non_empty_categories()

        # Both should have artists
        assert MediaType.ARTIST in music_result.profile.non_empty_categories()
        assert MediaType.ARTIST in shelf_result.profile.non_empty_categories()

    def test_connector_result_error_handling(self):
        from compatibility_engine.connectors.base import ConnectorResult

        result = ConnectorResult(success=False, error="Test error")
        assert result.success is False
        assert result.error == "Test error"
        assert result.profile is None

        result_with_warnings = ConnectorResult(
            success=True,
            profile=UserProfile(user_id="test"),
            warnings=["Warning 1", "Warning 2"]
        )
        assert len(result_with_warnings.warnings) == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])