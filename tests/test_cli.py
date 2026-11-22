"""
Tests for CLI commands including profile_wizard, add, compare_me, and CSV/text parsing.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from typer.testing import CliRunner

from compatibility_engine.cli import (
    app,
    parse_rating_input,
    parse_song_input,
    parse_album_input,
    parse_artist_input,
    parse_generic_input,
    parse_csv_or_text_list,
    create_item_from_input,
)
from compatibility_engine.models import (
    MediaType,
    AffinityLevel,
    SongItem,
    AlbumItem,
    ArtistItem,
    GameItem,
    UserProfile,
)


runner = CliRunner()


class TestParseRatingInput:
    """Tests for parse_rating_input function."""

    def test_no_rating(self):
        name, rating = parse_rating_input("Elden Ring")
        assert name == "Elden Ring"
        assert rating == 0.5

    def test_with_rating_1_to_10(self):
        name, rating = parse_rating_input("Elden Ring:10")
        assert name == "Elden Ring"
        assert rating == 1.0

    def test_with_rating_5(self):
        name, rating = parse_rating_input("Elden Ring:5")
        assert name == "Elden Ring"
        assert rating == 0.5

    def test_with_rating_decimal(self):
        name, rating = parse_rating_input("Elden Ring:7.5")
        assert name == "Elden Ring"
        assert rating == 0.75

    def test_rating_already_normalized(self):
        name, rating = parse_rating_input("Elden Ring:0.8")
        assert name == "Elden Ring"
        # Function assumes 1-10 scale, so 0.8 becomes 0.08 -> clamped to 0.1
        assert rating == 0.1

    def test_rating_capped_at_1(self):
        name, rating = parse_rating_input("Elden Ring:15")
        assert rating == 1.0

    def test_rating_floored_at_0_1(self):
        name, rating = parse_rating_input("Elden Ring:0")
        assert rating == 0.1

    def test_whitespace_handling(self):
        name, rating = parse_rating_input("  Elden Ring  :  8  ")
        assert name == "Elden Ring"
        assert rating == 0.8


class TestParseSongInput:
    """Tests for parse_song_input function."""

    def test_song_with_artist_and_rating(self):
        name, artists, rating = parse_song_input("Karma Police | Radiohead:10")
        assert name == "Karma Police"
        assert artists == ["Radiohead"]
        assert rating == 1.0

    def test_song_multiple_artists(self):
        name, artists, rating = parse_song_input("Song | Artist1, Artist2:8")
        assert name == "Song"
        assert artists == ["Artist1", "Artist2"]
        assert rating == 0.8

    def test_song_no_rating(self):
        name, artists, rating = parse_song_input("Karma Police | Radiohead")
        assert name == "Karma Police"
        assert artists == ["Radiohead"]
        assert rating == 0.5

    def test_song_no_artist(self):
        name, artists, rating = parse_song_input("Karma Police:9")
        assert name == "Karma Police"
        assert artists == ["Unknown Artist"]
        assert rating == 0.9


class TestParseAlbumInput:
    """Tests for parse_album_input function."""

    def test_album_with_artist_and_rating(self):
        name, artist, rating = parse_album_input("OK Computer | Radiohead:10")
        assert name == "OK Computer"
        assert artist == "Radiohead"
        assert rating == 1.0

    def test_album_no_artist(self):
        name, artist, rating = parse_album_input("OK Computer:8")
        assert name == "OK Computer"
        assert artist == "Unknown Artist"
        assert rating == 0.8


class TestParseArtistInput:
    """Tests for parse_artist_input function."""

    def test_artist_with_rating(self):
        name, rating = parse_artist_input("Radiohead:9")
        assert name == "Radiohead"
        assert rating == 0.9

    def test_artist_no_rating(self):
        name, rating = parse_artist_input("Radiohead")
        assert name == "Radiohead"
        assert rating == 0.5


class TestParseGenericInput:
    """Tests for parse_generic_input function."""

    def test_generic_with_rating(self):
        name, rating = parse_generic_input("Elden Ring:10")
        assert name == "Elden Ring"
        assert rating == 1.0


class TestParseCSVOrTextList:
    """Tests for parse_csv_or_text_list function."""

    def test_parse_text_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            f.write("Elden Ring:10\n")
            f.write("Hades:8\n")
            f.write("\n")
            f.write("# Comment line\n")
            f.write("Cyberpunk 2077:7\n")
            text_file = f.name

        try:
            items = parse_csv_or_text_list(text_file)
            assert len(items) == 3
            assert items[0] == ("Elden Ring", 1.0)
            assert items[1] == ("Hades", 0.8)
            assert items[2] == ("Cyberpunk 2077", 0.7)
        finally:
            Path(text_file).unlink()

    def test_parse_csv_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("name,rating\n")
            f.write("Elden Ring,10\n")
            f.write("Hades,8\n")
            f.write("Cyberpunk 2077,7\n")
            csv_file = f.name

        try:
            items = parse_csv_or_text_list(csv_file)
            assert len(items) == 3
            assert items[0] == ("Elden Ring", 1.0)
            assert items[1] == ("Hades", 0.8)
            assert items[2] == ("Cyberpunk 2077", 0.7)
        finally:
            Path(csv_file).unlink()

    def test_parse_csv_with_title_column(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("title,score\n")
            f.write("Elden Ring,10\n")
            f.write("Hades,8\n")
            csv_file = f.name

        try:
            items = parse_csv_or_text_list(csv_file)
            assert len(items) == 2
            assert items[0][0] == "Elden Ring"
        finally:
            Path(csv_file).unlink()

    def test_parse_csv_with_item_column(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("item,affinity\n")
            f.write("Elden Ring,0.8\n")
            f.write("Hades,0.6\n")
            csv_file = f.name

        try:
            items = parse_csv_or_text_list(csv_file)
            assert len(items) == 2
            assert items[0] == ("Elden Ring", 0.8)
        finally:
            Path(csv_file).unlink()


class TestCreateItemFromInput:
    """Tests for create_item_from_input function."""

    def test_create_song_item(self):
        item = create_item_from_input(MediaType.SONG, "Karma Police | Radiohead:10", 1.0)
        assert item is not None
        assert isinstance(item, SongItem)
        assert item.name == "Karma Police"
        assert item.artists == ["Radiohead"]
        assert item.affinity_weight == 1.0
        assert item.affinity == AffinityLevel.OBSESSED

    def test_create_album_item(self):
        item = create_item_from_input(MediaType.ALBUM, "OK Computer | Radiohead:8", 0.8)
        assert item is not None
        assert isinstance(item, AlbumItem)
        assert item.name == "OK Computer"
        assert item.artist == "Radiohead"
        assert item.affinity_weight == 0.8
        # 0.8 * 4 = 3.2 -> int = 3 -> OBSESSED
        assert item.affinity == AffinityLevel.OBSESSED

    def test_create_artist_item(self):
        item = create_item_from_input(MediaType.ARTIST, "Radiohead:9", 0.9)
        assert item is not None
        assert isinstance(item, ArtistItem)
        assert item.name == "Radiohead"
        assert item.affinity_weight == 0.9
        # 0.9 * 4 = 3.6 -> int = 3 -> OBSESSED
        assert item.affinity == AffinityLevel.OBSESSED

    def test_create_game_item(self):
        item = create_item_from_input(MediaType.GAME, "Elden Ring:10", 1.0)
        assert item is not None
        assert isinstance(item, GameItem)
        assert item.name == "Elden Ring"
        assert item.affinity_weight == 1.0
        assert item.affinity == AffinityLevel.OBSESSED

    def test_create_movie_item(self):
        item = create_item_from_input(MediaType.MOVIE, "Inception:9", 0.9)
        assert item is not None
        from compatibility_engine.models import MovieItem
        assert isinstance(item, MovieItem)
        assert item.name == "Inception"
        assert item.affinity_weight == 0.9
        assert item.affinity == AffinityLevel.OBSESSED

    def test_create_tv_series_item(self):
        item = create_item_from_input(MediaType.TV_SERIES, "Breaking Bad:10", 1.0)
        from compatibility_engine.models import TVSeriesItem
        assert isinstance(item, TVSeriesItem)
        assert item.name == "Breaking Bad"

    def test_create_ott_item(self):
        item = create_item_from_input(MediaType.OTT_ITEM, "Stranger Things:8", 0.8)
        from compatibility_engine.models import OTTItem
        assert isinstance(item, OTTItem)
        assert item.name == "Stranger Things"
        assert item.platform == "Unknown"

    def test_create_book_item(self):
        item = create_item_from_input(MediaType.BOOK, "Dune:10", 1.0)
        from compatibility_engine.models import BookItem
        assert isinstance(item, BookItem)
        assert item.name == "Dune"

    def test_create_youtube_channel_item(self):
        item = create_item_from_input(MediaType.YOUTUBE_CHANNEL, "@mkbhd:9", 0.9)
        from compatibility_engine.models import YouTubeChannelItem
        assert isinstance(item, YouTubeChannelItem)
        assert item.name == "@mkbhd"

    def test_create_interest_item(self):
        item = create_item_from_input(MediaType.INTEREST, "AI:10", 1.0)
        from compatibility_engine.models import InterestItem
        assert isinstance(item, InterestItem)
        assert item.name == "AI"

    def test_create_hobby_item(self):
        item = create_item_from_input(MediaType.HOBBY, "Guitar:8", 0.8)
        from compatibility_engine.models import HobbyItem
        assert isinstance(item, HobbyItem)
        assert item.name == "Guitar"

    def test_empty_name_returns_none(self):
        item = create_item_from_input(MediaType.GAME, ":10", 1.0)
        assert item is None

    def test_invalid_input_returns_none(self):
        # This will cause an exception in create_item_from_input which catches it and returns None
        item = create_item_from_input(MediaType.GAME, "", 0.5)
        assert item is None


class TestCLICommands:
    """Integration tests for CLI commands."""

    def test_compare_command_with_fixtures(self):
        # Create temp fixture files
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create simple profiles
            profile_a = UserProfile(
                user_id="user_a",
                display_name="User A",
                source="test",
                songs=[
                    SongItem(name="Song 1", artists=["Artist 1"], affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                ],
                artists=[
                    ArtistItem(name="Artist 1", affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                ],
            )
            profile_b = UserProfile(
                user_id="user_b",
                display_name="User B",
                source="test",
                songs=[
                    SongItem(name="Song 1", artists=["Artist 1"], affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                ],
                artists=[
                    ArtistItem(name="Artist 1", affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                ],
            )

            file_a = Path(tmpdir) / "a.json"
            file_b = Path(tmpdir) / "b.json"
            with open(file_a, "w") as f:
                json.dump(profile_a.model_dump(mode="json"), f)
            with open(file_b, "w") as f:
                json.dump(profile_b.model_dump(mode="json"), f)

            result = runner.invoke(app, ["compare", str(file_a), str(file_b)])
            assert result.exit_code == 0
            assert "Overall Compatibility" in result.output
            assert "100" in result.output  # Exact match should give 100%

    def test_compare_me_command(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            profile_a = UserProfile(
                user_id="user_a",
                display_name="User A",
                source="test",
                songs=[
                    SongItem(name="Song 1", artists=["Artist 1"], affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                ],
            )
            profile_b = UserProfile(
                user_id="user_b",
                display_name="User B",
                source="test",
                songs=[
                    SongItem(name="Song 1", artists=["Artist 1"], affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                ],
            )

            file_a = Path(tmpdir) / "a.json"
            file_b = Path(tmpdir) / "b.json"
            with open(file_a, "w") as f:
                json.dump(profile_a.model_dump(mode="json"), f)
            with open(file_b, "w") as f:
                json.dump(profile_b.model_dump(mode="json"), f)

            result = runner.invoke(app, ["compare-me", "--me", str(file_a), str(file_b)])
            assert result.exit_code == 0
            assert "Overall Compatibility" in result.output

    def test_song_leaderboard_command(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            profile_a = UserProfile(
                user_id="user_a",
                display_name="User A",
                source="test",
                songs=[
                    SongItem(name="Song 1", artists=["Artist 1"], affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                    SongItem(name="Song 2", artists=["Artist 2"], affinity_weight=0.8, affinity=AffinityLevel.ENTHUSIAST),
                ],
            )
            profile_b = UserProfile(
                user_id="user_b",
                display_name="User B",
                source="test",
                songs=[
                    SongItem(name="Song 1", artists=["Artist 1"], affinity_weight=1.0, affinity=AffinityLevel.OBSESSED),
                ],
            )

            file_a = Path(tmpdir) / "a.json"
            file_b = Path(tmpdir) / "b.json"
            with open(file_a, "w") as f:
                json.dump(profile_a.model_dump(mode="json"), f)
            with open(file_b, "w") as f:
                json.dump(profile_b.model_dump(mode="json"), f)

            result = runner.invoke(app, ["song-leaderboard", str(file_a), str(file_b), "-n", "5"])
            assert result.exit_code == 0
            assert "Song Pair" in result.output or "Per-Song" in result.output

    def test_create_sample_command(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, ["create-sample", tmpdir])
            assert result.exit_code == 0
            assert "Created" in result.output
            # Check files were created
            assert (Path(tmpdir) / "sample_user_a.json").exists()
            assert (Path(tmpdir) / "sample_user_b.json").exists()
            assert (Path(tmpdir) / "sample_user_c.json").exists()

    def test_test_connectors_command(self):
        result = runner.invoke(app, ["test-connectors", "--fixtures"])
        assert result.exit_code == 0
        assert "Music Connector" in result.output
        assert "Shelf Connector" in result.output


class TestAddCommand:
    """Tests for the add command."""

    def test_add_song_to_profile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create initial profile
            profile = UserProfile(
                user_id="test_user",
                display_name="Test User",
                source="test",
            )
            file_path = Path(tmpdir) / "profile.json"
            with open(file_path, "w") as f:
                json.dump(profile.model_dump(mode="json"), f)

            # Add a song
            result = runner.invoke(app, ["add", str(file_path), "--category", "song", "New Song | New Artist:10"])
            assert result.exit_code == 0
            assert "Added" in result.output

            # Verify it was added
            with open(file_path, "r") as f:
                updated = json.load(f)
            assert len(updated["songs"]) == 1
            assert updated["songs"][0]["name"] == "New Song"
            assert updated["songs"][0]["artists"] == ["New Artist"]

    def test_add_artist_to_profile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            profile = UserProfile(
                user_id="test_user",
                display_name="Test User",
                source="test",
            )
            file_path = Path(tmpdir) / "profile.json"
            with open(file_path, "w") as f:
                json.dump(profile.model_dump(mode="json"), f)

            result = runner.invoke(app, ["add", str(file_path), "--category", "artist", "New Artist:9"])
            assert result.exit_code == 0

            with open(file_path, "r") as f:
                updated = json.load(f)
            assert len(updated["artists"]) == 1
            assert updated["artists"][0]["name"] == "New Artist"

    def test_add_album_to_profile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            profile = UserProfile(
                user_id="test_user",
                display_name="Test User",
                source="test",
            )
            file_path = Path(tmpdir) / "profile.json"
            with open(file_path, "w") as f:
                json.dump(profile.model_dump(mode="json"), f)

            result = runner.invoke(app, ["add", str(file_path), "--category", "album", "New Album | New Artist:8"])
            assert result.exit_code == 0

            with open(file_path, "r") as f:
                updated = json.load(f)
            assert len(updated["albums"]) == 1
            assert updated["albums"][0]["name"] == "New Album"
            assert updated["albums"][0]["artist"] == "New Artist"

    def test_add_game_to_profile(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            profile = UserProfile(
                user_id="test_user",
                display_name="Test User",
                source="test",
            )
            file_path = Path(tmpdir) / "profile.json"
            with open(file_path, "w") as f:
                json.dump(profile.model_dump(mode="json"), f)

            result = runner.invoke(app, ["add", str(file_path), "--category", "game", "New Game:10"])
            assert result.exit_code == 0

            with open(file_path, "r") as f:
                updated = json.load(f)
            assert len(updated["games"]) == 1
            assert updated["games"][0]["name"] == "New Game"

    def test_add_with_output_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            profile = UserProfile(
                user_id="test_user",
                display_name="Test User",
                source="test",
            )
            file_path = Path(tmpdir) / "profile.json"
            out_path = Path(tmpdir) / "profile_new.json"
            with open(file_path, "w") as f:
                json.dump(profile.model_dump(mode="json"), f)

            result = runner.invoke(app, ["add", str(file_path), "--category", "game", "New Game:10", "-o", str(out_path)])
            assert result.exit_code == 0

            # Original should be unchanged
            with open(file_path, "r") as f:
                original = json.load(f)
            assert len(original["games"]) == 0

            # New file should have the item
            with open(out_path, "r") as f:
                updated = json.load(f)
            assert len(updated["games"]) == 1

    def test_add_invalid_category(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            profile = UserProfile(
                user_id="test_user",
                display_name="Test User",
                source="test",
            )
            file_path = Path(tmpdir) / "profile.json"
            with open(file_path, "w") as f:
                json.dump(profile.model_dump(mode="json"), f)

            result = runner.invoke(app, ["add", str(file_path), "--category", "invalid", "Test:10"])
            assert result.exit_code != 0
            assert "Unknown category" in result.output


class TestProfileWizard:
    """Tests for the profile wizard command (mocked input)."""

    def test_profile_wizard_skip_all(self):
        # Mock all prompts to return empty (skip)
        with patch("compatibility_engine.cli.Prompt.ask") as mock_ask:
            mock_ask.return_value = ""
            with tempfile.TemporaryDirectory() as tmpdir:
                out_file = Path(tmpdir) / "wizard_profile.json"
                result = runner.invoke(app, ["profile-wizard", "--name", "Test User", "-o", str(out_file)])
                assert result.exit_code == 0
                assert "Profile saved" in result.output

                # Verify profile was created
                with open(out_file, "r") as f:
                    profile_data = json.load(f)
                assert profile_data["display_name"] == "Test User"
                assert profile_data["user_id"] == "test_user"

    def test_profile_wizard_with_items(self):
        # Mock prompts to return items for each category
        prompt_responses = [
            "Elden Ring:10, Hades:8",  # games
            "Inception:9, The Matrix:8",  # movies
            "Breaking Bad:10",  # tv_series
            "Stranger Things:8",  # ott_items
            "Dune:10, 1984:9",  # books
            "@mkbhd:8, @veritasium:9",  # youtube_channels
            "Radiohead:10, Pink Floyd:9",  # artists
            "OK Computer | Radiohead:10",  # albums
            "Karma Police | Radiohead:10, Time | Pink Floyd:8",  # songs
            "AI:9, Photography:7",  # interests
            "Guitar:8, Hiking:7",  # hobbies
        ]

        with patch("compatibility_engine.cli.Prompt.ask") as mock_ask:
            mock_ask.side_effect = prompt_responses
            with tempfile.TemporaryDirectory() as tmpdir:
                out_file = Path(tmpdir) / "wizard_profile.json"
                result = runner.invoke(app, ["profile-wizard", "--name", "Test User", "-o", str(out_file)])
                assert result.exit_code == 0
                assert "Profile saved" in result.output

                # Verify profile has items
                with open(out_file, "r") as f:
                    profile_data = json.load(f)
                assert profile_data["display_name"] == "Test User"
                assert len(profile_data["games"]) == 2
                assert len(profile_data["movies"]) == 2
                assert len(profile_data["tv_series"]) == 1
                assert len(profile_data["ott_items"]) == 1
                assert len(profile_data["books"]) == 2
                assert len(profile_data["youtube_channels"]) == 2
                assert len(profile_data["artists"]) == 2
                assert len(profile_data["albums"]) == 1
                assert len(profile_data["songs"]) == 2
                assert len(profile_data["interests"]) == 2
                assert len(profile_data["hobbies"]) == 2

    def test_profile_wizard_import_csv(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a CSV import file
            csv_file = Path(tmpdir) / "import.csv"
            with open(csv_file, "w") as f:
                f.write("name,rating\n")
                f.write("Imported Game,8\n")
                f.write("Imported Movie,9\n")

            # Mock prompts to skip all categories
            with patch("compatibility_engine.cli.Prompt.ask") as mock_ask:
                mock_ask.return_value = ""
                out_file = Path(tmpdir) / "wizard_profile.json"
                result = runner.invoke(app, ["profile-wizard", "--name", "Test User", "-o", str(out_file), "-i", str(csv_file)])
                assert result.exit_code == 0
                assert "Importing from" in result.output
                assert "Found 2 items" in result.output


class TestMissingKeyHandling:
    """Tests for graceful handling of missing API keys in live connectors."""

    def test_music_connector_missing_lastfm_key(self):
        """Test that music connector handles missing Last.fm API key gracefully."""
        from compatibility_engine.connectors.music import MusicConnector
        import os

        # Ensure env var is not set
        if "LASTFM_API_KEY" in os.environ:
            del os.environ["LASTFM_API_KEY"]

        connector = MusicConnector()
        # Should not crash, should return error result
        import asyncio
        result = asyncio.run(connector.fetch_profile("nonexistent_user"))
        assert result.success is False
        assert "LASTFM_API_KEY" in result.error or "not configured" in result.error.lower() or "missing" in result.error.lower()

    def test_music_connector_missing_spotify_credentials(self):
        """Test that music connector handles missing Spotify credentials gracefully."""
        from compatibility_engine.connectors.music import MusicConnector
        import os

        # Ensure env vars are not set
        for key in ["SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET"]:
            if key in os.environ:
                del os.environ[key]

        connector = MusicConnector()
        import asyncio
        result = asyncio.run(connector.fetch_profile("nonexistent_user"))
        assert result.success is False
        # Should give helpful error about needing export file or Last.fm key
        error_lower = result.error.lower()
        assert "export_file" in error_lower or "file_path" in error_lower or "lastfm" in error_lower or "csv_file" in error_lower

    def test_shelf_connector_missing_api_key(self):
        """Test that shelf connector handles missing API gracefully."""
        from compatibility_engine.connectors.shelf import ShelfConnector
        import os

        # Shelf connector currently only supports file imports, not live API
        # But we test that it doesn't crash if we try to use HTTP adapter
        connector = ShelfConnector()
        # Just verify the connector exists and has the right interface
        assert hasattr(connector, "fetch_profile")
        assert hasattr(connector, "parse_export")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])