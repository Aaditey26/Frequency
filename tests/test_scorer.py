"""
Unit tests for the compatibility scorer.
"""

from __future__ import annotations

import pytest

from compatibility_engine import (
    CompatibilityScorer,
    EngineConfig,
    MediaType,
    ScoringConfig,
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
        # Use default config (no confidence_k override) for most tests
        self.scorer = CompatibilityScorer()

    def create_minimal_profile(self, user_id: str, items: dict[MediaType, list]) -> UserProfile:
        """Helper to create a profile with specific items."""
        profile = UserProfile(user_id=user_id)
        for media_type, item_list in items.items():
            getattr(profile, media_type.value + "s").extend(item_list)
        return profile

    def test_identical_profiles(self):
        """Test that identical profiles give 100% compatibility with default config."""
        # Need enough items for high confidence (n_union >= 10 for k=3 -> conf >= 0.77)
        songs = [
            SongItem(name=f"Song {i}", artists=[f"Artist {i}"], affinity="enthusiast")
            for i in range(10)
        ]
        profile_a = self.create_minimal_profile("a", {MediaType.SONG: songs})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: songs})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        assert report.overall_score == 100.0
        assert len(report.domain_scores) == 1
        assert report.domain_scores[0].score == 100.0
        assert report.domain_scores[0].confidence > 0.75  # High confidence with 10 items

    def test_identical_single_item_with_confidence_override(self):
        """Test that identical single-item profiles score 100 with confidence disabled."""
        config = EngineConfig(scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0))
        scorer = CompatibilityScorer(config)

        song = SongItem(name="Test Song", artists=["Test Artist"], affinity="enthusiast")
        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song]})

        report = scorer.compute_compatibility(profile_a, profile_b)

        assert report.overall_score == 100.0
        assert report.domain_scores[0].score == 100.0
        assert report.domain_scores[0].confidence == 1.0

    def test_self_comparison_returns_100(self):
        """Test that comparing a profile with itself returns exactly 100 (default config)."""
        songs = [
            SongItem(name=f"Song {i}", artists=[f"Artist {i}"], affinity="enthusiast")
            for i in range(10)
        ]
        profile = self.create_minimal_profile("self", {MediaType.SONG: songs})

        report = self.scorer.compute_compatibility(profile, profile)

        assert report.overall_score == 100.0
        assert len(report.domain_scores) == 1
        assert report.domain_scores[0].score == 100.0

    def test_single_item_self_comparison_returns_100(self):
        """Test that a single-item profile compared with itself scores exactly 100 (default config).

        This verifies the confidence adjustment never lowers the displayed overall score
        for identical profiles, even with minimal data (n_union=1, confidence=0.25).
        """
        game = GameItem(name="Hades", affinity="obsessed")
        profile = self.create_minimal_profile("self", {MediaType.GAME: [game]})

        report = self.scorer.compute_compatibility(profile, profile)

        assert report.overall_score == 100.0
        assert len(report.domain_scores) == 1
        assert report.domain_scores[0].score == 100.0
        assert report.domain_scores[0].confidence == pytest.approx(0.25, rel=0.01)
        assert report.domain_scores[0].shared_count == 1
        assert report.domain_scores[0].n_union == 1

    def test_disjoint_profiles(self):
        """Test that profiles with no overlap give near-0 compatibility."""
        # Use enough items for high confidence so score isn't pulled toward prior
        songs_a = [
            SongItem(name=f"Song A {i}", artists=[f"Artist A {i}"], affinity="enthusiast")
            for i in range(10)
        ]
        songs_b = [
            SongItem(name=f"Song B {i}", artists=[f"Artist B {i}"], affinity="enthusiast")
            for i in range(10)
        ]

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: songs_a})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: songs_b})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Should be very low (< 5) with no matches
        assert report.overall_score < 5.0
        assert report.domain_scores[0].score < 5.0

    def test_symmetry(self):
        """Test that compatibility is symmetric: A vs B == B vs A."""
        songs_a = [
            SongItem(name=f"Song {i}", artists=[f"Artist {i}"], genres=["rock"], affinity="enthusiast")
            for i in range(5)
        ]
        songs_b = [
            SongItem(name=f"Song {i}", artists=[f"Artist {i}"], genres=["rock"], affinity="enthusiast")
            for i in range(3, 8)  # Overlap on 3, 4
        ]

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: songs_a})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: songs_b})

        report_ab = self.scorer.compute_compatibility(profile_a, profile_b)
        report_ba = self.scorer.compute_compatibility(profile_b, profile_a)

        assert report_ab.overall_score == report_ba.overall_score
        for ds_ab, ds_ba in zip(report_ab.domain_scores, report_ba.domain_scores):
            assert ds_ab.score == ds_ba.score
            assert ds_ab.confidence == ds_ba.confidence

    def test_sequel_blocking_fallout_3_vs_4(self):
        """Test that Fallout 3 vs Fallout 4 doesn't match due to sequel blocking."""
        game_a = GameItem(name="Fallout 3", tags=["rpg", "post-apocalyptic"], genres=["open world"], affinity="enthusiast")
        game_b = GameItem(name="Fallout 4", tags=["rpg", "post-apocalyptic"], genres=["open world"], affinity="enthusiast")

        profile_a = self.create_minimal_profile("a", {MediaType.GAME: [game_a]})
        profile_b = self.create_minimal_profile("b", {MediaType.GAME: [game_b]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Should NOT match (sequel blocking)
        ds = report.domain_scores[0]
        assert ds.score == 0.0  # No exact match, fuzzy blocked
        assert ds.shared_count == 0
        assert "Fallout 3" in ds.distinctive_a
        assert "Fallout 4" in ds.distinctive_b

    def test_partial_overlap(self):
        """Test partial overlap reflects shared and unmatched items in principled algorithm."""
        # Use config with confidence_k=0 to isolate algorithm behavior
        config = EngineConfig(scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0))
        scorer = CompatibilityScorer(config)

        song_shared = SongItem(name="Shared Song", artists=["Shared Artist"], affinity="regular")
        song_a_only = SongItem(name="Song Alpha", artists=["Artist A"], affinity="regular")
        song_b_only = SongItem(name="Song Beta", artists=["Artist B"], affinity="regular")

        profile_a = self.create_minimal_profile(
            "a", {MediaType.SONG: [song_shared, song_a_only]}
        )
        profile_b = self.create_minimal_profile(
            "b", {MediaType.SONG: [song_shared, song_b_only]}
        )

        report = scorer.compute_compatibility(profile_a, profile_b)

        # With principled algorithm: 1 matched pair + 1 unmatched each
        # Weighted Jaccard = 0.5/1.5 = 0.333, tag_cosine < 1.0
        # Score reflects partial overlap, not 100
        ds = report.get_domain_score(MediaType.SONG)
        assert ds is not None
        assert ds.shared_count == 1  # One exact match
        assert ds.total_a == 2
        assert ds.total_b == 2
        assert "Song Alpha" in ds.distinctive_a
        assert "Song Beta" in ds.distinctive_b
        # Principled algorithm fields
        assert ds.entity_jaccard == pytest.approx(1/3, rel=0.01)  # 0.5/1.5
        assert 0.0 < ds.tag_cosine < 1.0
        assert 0.0 < ds.adjusted_score < 100.0
        assert ds.confidence == 1.0  # confidence_k=0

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
            },
            scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0),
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
        """Test that affinity weights affect weighted Jaccard and tag vectors."""
        # Use config with min_items_for_tags=1 to enable tag similarity for single items
        config = EngineConfig(scoring=ScoringConfig(
            confidence_k=0.0,
            confidence_prior=100.0,
            min_items_for_tags=1,
        ))
        scorer = CompatibilityScorer(config)

        # Same song name (exact match) but different affinities
        song_high = SongItem(name="Same Song", artists=["Artist"], affinity="obsessed")  # weight 1.0
        song_low = SongItem(name="Same Song", artists=["Artist"], affinity="casual")  # weight 0.25

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song_high]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song_low]})

        report = scorer.compute_compatibility(profile_a, profile_b)

        ds = report.domain_scores[0]
        # Exact match -> entity_jaccard = min(1.0, 0.25)/max(1.0, 0.25) = 0.25
        assert ds.entity_jaccard == pytest.approx(0.25, rel=0.01)
        # Same tags -> tag_cosine = 1.0 (same direction)
        assert ds.tag_cosine == pytest.approx(1.0, rel=0.01)
        # Combined = 0.7 * 0.25 + 0.3 * 1.0 = 0.475
        assert ds.adjusted_score == pytest.approx(47.5, rel=0.01)

        # Compare with both casual (should give higher Jaccard)
        song_casual1 = SongItem(name="Same Song", artists=["Artist"], affinity="casual")
        song_casual2 = SongItem(name="Same Song", artists=["Artist"], affinity="casual")
        profile_c = self.create_minimal_profile("c", {MediaType.SONG: [song_casual1]})
        profile_d = self.create_minimal_profile("d", {MediaType.SONG: [song_casual2]})
        report2 = scorer.compute_compatibility(profile_c, profile_d)
        ds2 = report2.domain_scores[0]
        # Both casual: entity_jaccard = min(0.25, 0.25)/max(0.25, 0.25) = 1.0
        assert ds2.entity_jaccard == pytest.approx(1.0, rel=0.01)
        assert ds2.adjusted_score > ds.adjusted_score  # Both casual scores higher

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
        """Test song scoring falls back gracefully without audio features.

        Uses exact name match to ensure domain score > 0.
        """
        song_a = SongItem(name="Same Song", artists=["Shared Artist"], genres=["rock"], affinity="enthusiast")
        song_b = SongItem(name="Same Song", artists=["Shared Artist"], genres=["rock"], affinity="enthusiast")

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song_a]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song_b]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        # Exact match should give high score
        assert report.overall_score == 100.0
        ds = report.domain_scores[0]
        assert ds.score == 100.0
        assert ds.entity_jaccard == 1.0

    def test_convenience_function(self):
        """Test the compute_compatibility convenience function."""
        song = SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song]})

        # Convenience function uses default config, so we need to pass custom config
        config = EngineConfig(scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0))
        report = compute_compatibility(profile_a, profile_b, config)

        assert report.overall_score == 100.0

    def test_domain_score_details(self):
        """Test that domain scores include detailed breakdown."""
        song1 = SongItem(name="Shared Song Title", artists=["Shared Artist"], affinity="enthusiast")
        song2 = SongItem(name="Track Alpha", artists=["Artist Alpha"], affinity="regular")
        song3 = SongItem(name="Track Beta", artists=["Artist Beta"], affinity="regular")

        profile_a = self.create_minimal_profile("a", {MediaType.SONG: [song1, song2]})
        profile_b = self.create_minimal_profile("b", {MediaType.SONG: [song1, song3]})

        report = self.scorer.compute_compatibility(profile_a, profile_b)

        ds = report.get_domain_score(MediaType.SONG)
        assert ds is not None
        assert ds.shared_count == 1
        assert ds.total_a == 2
        assert ds.total_b == 2
        assert "Shared Song Title" in ds.top_shared_items
        assert "Track Alpha" in ds.distinctive_a
        assert "Track Beta" in ds.distinctive_b
        # Check principled algorithm fields
        assert ds.entity_jaccard > 0.0
        assert ds.n_union == 3  # 1 matched + 1 unmatched A + 1 unmatched B


class TestCustomConfig:
    def test_custom_domain_weights(self):
        """Test custom domain weights are respected."""
        config = EngineConfig(
            domain_weights={
                MediaType.SONG: 0.8,
                MediaType.ARTIST: 0.2,
            },
            scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0),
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
        """Test custom scoring parameters for principled algorithm."""
        from compatibility_engine import ScoringConfig
        config = EngineConfig(
            scoring=ScoringConfig(
                domain_alpha=0.5,  # Equal weight to Jaccard and tag cosine
                confidence_k=0.0,  # Disable confidence adjustment
                confidence_prior=100.0,
                idf_smoothing=0.5,
                min_items_for_tags=1,
            )
        )
        scorer = CompatibilityScorer(config)

        # Two songs with same name (exact match) but different tags/genres
        song1 = SongItem(name="Song", artists=["Artist"], genres=["rock"], tags=["rock"], affinity="enthusiast")
        song2 = SongItem(name="Song", artists=["Artist"], genres=["pop"], tags=["pop"], affinity="enthusiast")

        profile_a = UserProfile(user_id="a", songs=[song1])
        profile_b = UserProfile(user_id="b", songs=[song2])

        report = scorer.compute_compatibility(profile_a, profile_b)

        # Exact name match -> entity_jaccard = 1.0
        # But different tags -> tag_cosine < 1.0
        # With alpha=0.5: combined = 0.5 * 1.0 + 0.5 * tag_cosine
        ds = report.domain_scores[0]
        assert ds.entity_jaccard == 1.0
        assert ds.tag_cosine < 1.0
        assert 0.0 < ds.adjusted_score < 100.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])