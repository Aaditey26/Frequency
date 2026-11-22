"""
Unit tests for data models.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from compatibility_engine.models import (
    AlbumItem,
    ArtistItem,
    AudioFeatures,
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


class TestAudioFeatures:
    def test_audio_features_creation(self):
        af = AudioFeatures(
            tempo=120.0,
            energy=0.8,
            valence=0.6,
            danceability=0.7,
            acousticness=0.1,
        )
        assert af.tempo == 120.0
        assert af.energy == 0.8

    def test_audio_features_to_vector(self):
        af = AudioFeatures(tempo=120.0, energy=0.8, valence=0.6)
        vec = af.to_vector()
        assert len(vec) == 12
        assert vec[0] == 120.0 / 200.0  # normalized tempo
        assert vec[1] == 0.8  # energy
        assert vec[2] == 0.6  # valence

    def test_audio_features_has_features(self):
        af_empty = AudioFeatures()
        assert not af_empty.has_features()

        af_partial = AudioFeatures(tempo=120.0)
        assert af_partial.has_features()

    def test_audio_features_validation(self):
        with pytest.raises(ValidationError):
            AudioFeatures(energy=1.5)  # > 1.0
        with pytest.raises(ValidationError):
            AudioFeatures(valence=-0.1)  # < 0.0
        with pytest.raises(ValidationError):
            AudioFeatures(key=12)  # > 11


class TestBaseItem:
    def test_normalized_name(self):
        item = GameItem(name="  The Witcher 3  ")
        assert item.normalized_name() == "the witcher 3"

    def test_all_tags(self):
        item = GameItem(name="Test", tags=["RPG", "Open World"], genres=["Action", "Adventure"])
        tags = item.all_tags()
        assert "rpg" in tags
        assert "open world" in tags
        assert "action" in tags
        assert "adventure" in tags

    def test_affinity_weight_auto_set(self):
        item = GameItem(name="Test", affinity="enthusiast")
        assert item.affinity_weight == 0.75

    def test_explicit_affinity_weight(self):
        item = GameItem(name="Test", affinity="casual", affinity_weight=0.9)
        assert item.affinity_weight == 0.9


class TestSongItem:
    def test_song_creation_minimal(self):
        song = SongItem(name="Test Song", artists=["Test Artist"])
        assert song.name == "Test Song"
        assert song.artists == ["Test Artist"]

    def test_song_with_audio_features(self):
        af = AudioFeatures(tempo=120.0, energy=0.8)
        song = SongItem(name="Test", artists=["Artist"], audio_features=af)
        assert song.audio_features is not None
        assert song.audio_features.tempo == 120.0

    def test_song_artist_added_to_tags(self):
        song = SongItem(name="Test", artists=["Radiohead"], tags=["rock"])
        assert "radiohead" in [t.lower() for t in song.tags]


class TestUserProfile:
    def test_profile_creation(self):
        profile = UserProfile(user_id="user123", display_name="Test User")
        assert profile.user_id == "user123"
        assert profile.display_name == "Test User"

    def test_get_items_by_type(self):
        profile = UserProfile(user_id="user1")
        profile.games.append(GameItem(name="Game 1"))
        profile.games.append(GameItem(name="Game 2"))
        profile.movies.append(MovieItem(name="Movie 1"))

        games = profile.get_items_by_type(MediaType.GAME)
        assert len(games) == 2

        movies = profile.get_items_by_type(MediaType.MOVIE)
        assert len(movies) == 1

    def test_non_empty_categories(self):
        profile = UserProfile(user_id="user1")
        profile.games.append(GameItem(name="Game 1"))
        profile.artists.append(ArtistItem(name="Artist 1"))

        cats = profile.non_empty_categories()
        assert MediaType.GAME in cats
        assert MediaType.ARTIST in cats
        assert MediaType.MOVIE not in cats

    def test_total_affinity_weight(self):
        profile = UserProfile(user_id="user1")
        profile.games.append(GameItem(name="G1", affinity="enthusiast"))  # 0.75
        profile.games.append(GameItem(name="G2", affinity="regular"))  # 0.5

        total = profile.total_affinity_weight(MediaType.GAME)
        assert total == 1.25

    def test_all_items(self):
        profile = UserProfile(user_id="user1")
        profile.games.append(GameItem(name="G1"))
        profile.movies.append(MovieItem(name="M1"))
        profile.artists.append(ArtistItem(name="A1"))

        all_items = profile.all_items()
        assert len(all_items) == 3


class TestMediaTypeEnum:
    def test_all_media_types_present(self):
        expected = {
            "game", "movie", "tv_series", "ott_item", "book",
            "youtube_channel", "artist", "album", "song",
            "interest", "hobby"
        }
        actual = {mt.value for mt in MediaType}
        assert actual == expected


class TestModelValidation:
    def test_invalid_affinity_weight(self):
        with pytest.raises(ValidationError):
            GameItem(name="Test", affinity_weight=1.5)

    def test_invalid_rating(self):
        with pytest.raises(ValidationError):
            MovieItem(name="Test", rating=11.0)

    def test_ott_item_content_type(self):
        item = OTTItem(name="Test", platform="Netflix", content_type="series")
        assert item.content_type == "series"

        with pytest.raises(ValidationError):
            OTTItem(name="Test", platform="Netflix", content_type="invalid")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])