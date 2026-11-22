"""
Unit tests for the compatibility scorer.
"""

from __future__ import annotations

import pytest

from compatibility_engine import (
    CompatibilityScorer,
    EngineConfig,
    MediaType,
    UserProfile,
    compute_compatibility,
    create_music_fixture,
)
from compatibility_engine.models import (
    AlbumItem,
    ArtistItem,
    AudioFeatures,
    GameItem,
    MovieItem,
    SongItem,
    TVSeriesItem,
)


class TestCompatibilityScorer:
    def setup_method(self):
        self.scorer = CompatibilityScorer()

    def create_minimal_profile(self, user_id: str, items: dict[MediaType, list]) -> UserProfile:
        """Helper to create a profile with specific items."""
        profile = UserProfile(user_id=user_id)
        for media_type, item_list in items.items():
            getattr(profile, media_type.value + "s").extend(item_list)
        return profile

    def test_identical_profiles(self):
        """Test that identical profiles give 100% compatibility."""
        song = SongItem(name="Test Song", artists=["Test Artist"], affinity="enthusiast")
        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        assert report.overall_score == 100.0
        assert len(report.domain_scores) == 1
        assert report.domain_scores[0].score == 100.0

    def test_disjoint_profiles(self):
        """Test that profiles with no overlap give low compatibility."""
        song_a = SongItem(name="Completely Different Song Title", artists=["Artist A"], affinity="enthusiast")
        song_b = SongItem(name="Another Unrelated Track Name", artists=["Artist B"], affinity="enthusiast")

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song_a]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song_b]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Should be very low (but not necessarily 0 due to fuzzy matching)
        assert report.overall_score < 20.0

    def test_partial_overlap(self):
        """Test partial overlap gives high score (shared song is exact match)."""
        song_shared = SongItem(name="Shared Song", artists=["Shared Artist"], affinity="regular")
        song_a_only = SongItem(name="A Only", artists=["Artist A"], affinity="regular")
        song_b_only = SongItem(name="B Only", artists=["Artist B"], affinity="regular")

        profile_a = self.create_minimal_profile(
            "a", {MediaType.SONG: [song_shared, song_a_only]}
        )
        profile_b = self.create_minimal_profile(
            "b", {MediaType.SONG: [song_shared, song_b_only]}
        )

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Shared song is exact match, so domain score = 100
        assert report.overall_score == 100.0
        # But distinctive items should be tracked
        ds = report.get_domain_score(MediaType.SONG)
        assert ds is not None
        assert ds.shared_count == 1
        assert "A Only" in ds.distinctive_a
        assert "B Only" in ds.distinctive_b

    def test_missing_category_ignored(self):
        """Test that empty categories are ignored in weighting."""
        song = SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song]})
        # profile_b has no games, movies, etc.

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Only song domain should be scored
        assert len(report.domain_scores) == 1
        assert report.domain_scores[0].domain == MediaType.SONG

    def test_weight_normalization(self):
        """Test that weights normalize across shared categories."""
        config = EngineConfig(
            domain_weights={
                MediaType.SONG: 0.5,
                MediaType.ARTIST: 0.3,
                MediaType.GAME: 0.2,
            }
        )
        scorer = CompatibilityScorer(config)

        song = SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        artist = ArtistItem(name="Artist", affinity="enthusiast")

        profile_a = self.create_minimal_profile(
            "a", {MediaType.SONG: [song], MediaType.ARTIST: [artist]}
        )
        profile_b = self.create_minimal_profile(
            "b", {MediaType.SONG: [song], MediaType.ARTIST: [artist]}
        )

        report = scorer.compute_compatibility(profile_a, profile_b)

        # Both domains should be scored with normalized weights
        assert len(report.domain_scores) == 2
        total_weight = sum(ds.weight for ds in report.domain_scores)
        assert abs(total_weight - 1.0) < 0.001

    def test_affinity_weighting(self):
        """Test that high-affinity items contribute more."""
        song_high = SongItem(name="High", artists=["Artist"], affinity="obsessed")  # weight 1.0
        song_low = SongItem(name="Low", artists=["Artist"], affinity="casual")  # weight 0.25

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song_high]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song_low]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Should be high because it's the same song (exact match)
        # but weighted by affinity
        assert report.overall_score > 50.0

    def test_multi_domain_scoring(self):
        """Test scoring across multiple domains."""
        song = SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        movie = MovieItem(name="Movie", directors=["Director"], affinity="enthusiast")
        game = GameItem(name="Game", developers=["Dev"], affinity="enthusiast")

        profile_a = self.create_minimal_profile(
            "a", {MediaType.SONG: [song], MediaType.MOVIE: [movie], MediaType.GAME: [game]}
        )
        profile_b = self.create_minimal_profile(
            "b", {MediaType.SONG: [song], MediaType.MOVIE: [movie], MediaType.GAME: [game]}
        )

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        assert report.overall_score == 100.0
        assert len(report.domain_scores) == 3

    def test_song_compatibility_results(self):
        """Test that song compatibility results are generated."""
        song1 = SongItem(
            name="Song 1", artists=["Artist A"], album="Album 1",
            genres=["rock"], affinity="enthusiast",
            audio_features=AudioFeatures(tempo=120, energy=0.8)
        )
        song2 = SongItem(
            name="Song 2", artists=["Artist A"], album="Album 1",
            genres=["rock"], affinity="enthusiast",
            audio_features=AudioFeatures(tempo=122, energy=0.78)
        )
        song3 = SongItem(
            name="Song 3", artists=["Artist B"], album="Album 2",
            genres=["pop"], affinity="regular",
        )

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song1, song2]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song2, song3]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Should have pairwise results
        assert len(report.top_song_pairs) > 0
        # Should have per-song ratings
        assert len(report.per_song_ratings_a) == 2
        assert len(report.per_song_ratings_b) == 2

    def test_song_audio_fallback(self):
        """Test song scoring falls back gracefully without audio features."""
        song_a = SongItem(name="Song A", artists=["Shared Artist"], genres=["rock"], affinity="enthusiast")
        song_b = SongItem(name="Song B", artists=["Shared Artist"], genres=["rock"], affinity="enthusiast")

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song_a]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song_b]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Should still score based on shared artist and genre
        assert report.overall_score > 0.0

    def test_convenience_function(self):
        """Test the compute_compatibility convenience function."""
        song = SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song]})

        report = compute_compatibility(profile_a, profile_b)

        assert report.overall_score == 100.0

    def test_domain_score_details(self):
        """Test that domain scores include detailed breakdown."""
        song1 = SongItem(name="Shared Song Title", artists=["Shared Artist"], affinity="enthusiast")
        song2 = SongItem(name="Unique Song Alpha", artists=["Artist Alpha"], affinity="regular")
        song3 = SongItem(name="Unique Song Beta", artists=["Artist Beta"], affinity="regular")

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song1, song2]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song1, song3]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        ds = report.get_domain_score(MediaType.SONG)
        assert ds is not None
        assert ds.shared_count == 1
        assert ds.total_a == 2
        assert ds.total_b == 2
        assert "Shared Song Title" in ds.top_shared_items
        assert "Unique Song Alpha" in ds.distinctive_a
        assert "Unique Song Beta" in ds.distinctive_b


class TestCustomConfig:
    def test_custom_domain_weights(self):
        """Test custom domain weights are respected."""
        config = EngineConfig(
            domain_weights={
                MediaType.SONG: 0.8,
                MediaType.ARTIST: 0.2,
            }
        )
        scorer = CompatibilityScorer(config)

        song = SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        artist = ArtistItem(name="Artist", affinity="enthusiast")

        profile_a = UserProfile(user_id="a", songs=[song], artists=[artist])
        profile_b = UserProfile(user_id="b", songs=[song], artists=[artist])

        report = scorer.compute_compatibility(profile_a, profile_b)

        song_weight = next(ds.weight for ds in report.domain_scores if ds.domain == MediaType.SONG)
        artist_weight = next(ds.weight for ds in report.domain_scores if ds.domain == MediaType.ARTIST)

        # Weights should be normalized to sum to 1
        assert abs(song_weight - 0.8) < 0.01
        assert abs(artist_weight - 0.2) < 0.01

    def test_scoring_config_overrides(self):
        """Test custom scoring parameters."""
        from compatibility_engine import ScoringConfig
        config = EngineConfig(
            scoring=ScoringConfig(
                exact_match_score=50.0,  # Lower exact match score
                fuzzy_match_min_score=10.0,
                fuzzy_match_max_score=30.0,
                tag_overlap_weight=0.5,
                genre_overlap_weight=0.5,
                audio_similarity_weight=0.0,
                shared_artist_bonus=5.0,
                shared_album_bonus=3.0,
                affinity_weight_factor=0.1,
            )
        )
        scorer = CompatibilityScorer(config)

        song = SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        profile_a = UserProfile(user_id="a", songs=[song])
        profile_b = UserProfile(user_id="b", songs=[song])

        report = scorer.compute_compatibility(profile_a, profile_b)

        # Exact match should give 50 not 100
        assert report.overall_score == 50.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])