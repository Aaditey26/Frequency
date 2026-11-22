"""
Integration tests for the full compatibility engine pipeline.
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
    create_shelf_fixture,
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


class TestFullPipeline:
    def test_music_vs_shelf_fixture(self):
        """Test comparing music fixture with shelf fixture."""
        music_result = create_music_fixture("music_user")
        shelf_result = create_shelf_fixture("shelf_user")

        assert music_result.success
        assert shelf_result.success

        report = compute_compatibility(music_result.profile, shelf_result.profile)

        assert 0.0 <= report.overall_score <= 100.0
        assert len(report.domain_scores) > 0
        assert report.user_a_id == "music_user"
        assert report.user_b_id == "shelf_user"

    def test_two_music_fixtures(self):
        """Test comparing two music fixtures."""
        result_a = create_music_fixture("user_a", display_name="User A")
        result_b = create_music_fixture("user_b", display_name="User B")

        assert result_a.success
        assert result_b.success

        report = compute_compatibility(result_a.profile, result_b.profile)

        # Same fixture data should give high compatibility
        assert report.overall_score > 50.0

    def test_two_shelf_fixtures(self):
        """Test comparing two shelf fixtures."""
        result_a = create_shelf_fixture("user_a")
        result_b = create_shelf_fixture("user_b")

        assert result_a.success
        assert result_b.success

        report = compute_compatibility(result_a.profile, result_b.profile)

        assert report.overall_score > 50.0

    def test_report_serialization(self):
        """Test that reports can be serialized to JSON."""
        music_result = create_music_fixture("user_a")
        shelf_result = create_shelf_fixture("user_b")

        report = compute_compatibility(music_result.profile, shelf_result.profile)

        summary = report.to_summary_dict()

        assert "user_a" in summary
        assert "user_b" in summary
        assert "overall_score" in summary
        assert "domains" in summary
        assert "top_shared" in summary
        assert "top_song_pairs" in summary
        assert "computed_at" in summary

        # Verify it's JSON serializable
        import json
        json_str = json.dumps(summary, default=str)
        assert len(json_str) > 0

    def test_domain_weights_respected(self):
        """Test that custom domain weights affect overall score."""
        config = EngineConfig(
            domain_weights={
                MediaType.SONG: 0.9,
                MediaType.ARTIST: 0.1,
            }
        )

        song = SongItem(name="Shared Song", artists=["Shared Artist"], affinity="enthusiast")
        artist = ArtistItem(name="Different Artist", affinity="enthusiast")

        profile_a = UserProfile(user_id="a", songs=[song], artists=[artist])
        profile_b = UserProfile(user_id="b", songs=[song], artists=[ArtistItem(name="Other Artist", affinity="enthusiast")])

        # With song weight 0.9, overall should be close to song score
        report = compute_compatibility(profile_a, profile_b, config)

        song_ds = report.get_domain_score(MediaType.SONG)
        artist_ds = report.get_domain_score(MediaType.ARTIST)

        assert song_ds is not None
        assert artist_ds is not None
        # Song domain should dominate
        assert song_ds.weight > artist_ds.weight

    def test_song_leaderboard_generation(self):
        """Test that song leaderboard is properly generated."""
        # Create profiles with multiple songs
        songs_a = [
            SongItem(name="Song 1", artists=["Artist A"], genres=["rock"], affinity="enthusiast"),
            SongItem(name="Song 2", artists=["Artist B"], genres=["pop"], affinity="regular"),
            SongItem(name="Unique Song Title", artists=["Artist A"], genres=["rock"], affinity="obsessed"),
        ]
        songs_b = [
            SongItem(name="Song 4", artists=["Artist A"], genres=["rock"], affinity="enthusiast"),
            SongItem(name="Song 5", artists=["Artist C"], genres=["jazz"], affinity="regular"),
            SongItem(name="Unique Song Title", artists=["Artist A"], genres=["rock"], affinity="enthusiast"),  # Exact match
        ]

        profile_a = UserProfile(user_id="a", songs=songs_a)
        profile_b = UserProfile(user_id="b", songs=songs_b)

        report = compute_compatibility(profile_a, profile_b)

        # Should have top song pairs
        assert len(report.top_song_pairs) > 0
        # Exact match should be detected in all results
        exact_match = next((r for r in report.song_compatibility_results if r.match_breakdown.exact_match), None)
        assert exact_match is not None
        assert exact_match.song_a.name == "Unique Song Title"
        assert exact_match.song_b.name == "Unique Song Title"

    def test_per_song_ratings(self):
        """Test per-song ratings against user taste."""
        songs_a = [
            SongItem(name="Rock Song", artists=["Rock Band"], genres=["rock"], affinity="enthusiast"),
            SongItem(name="Pop Song", artists=["Pop Star"], genres=["pop"], affinity="regular"),
        ]
        songs_b = [
            SongItem(name="Rock Anthem", artists=["Rock Band"], genres=["rock"], affinity="obsessed"),
            SongItem(name="Jazz Piece", artists=["Jazz Artist"], genres=["jazz"], affinity="regular"),
        ]

        profile_a = UserProfile(user_id="a", songs=songs_a)
        profile_b = UserProfile(user_id="b", songs=songs_b)

        report = compute_compatibility(profile_a, profile_b)

        # User A's rock song should rate highly for user B (who likes rock)
        rock_rating = next(r for r in report.per_song_ratings_a if r.song_a.name == "Rock Song")
        pop_rating = next(r for r in report.per_song_ratings_a if r.song_a.name == "Pop Song")

        assert rock_rating.compatibility_score > pop_rating.compatibility_score


class TestEdgeCases:
    def test_empty_profiles(self):
        """Test handling of completely empty profiles."""
        profile_a = UserProfile(user_id="a")
        profile_b = UserProfile(user_id="b")

        report = compute_compatibility(profile_a, profile_b)

        assert report.overall_score == 0.0
        assert len(report.domain_scores) == 0

    def test_one_empty_profile(self):
        """Test one empty, one populated profile."""
        profile_a = UserProfile(user_id="a")
        profile_b = UserProfile(user_id="b", songs=[
            SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        ])

        report = compute_compatibility(profile_a, profile_b)

        assert report.overall_score == 0.0
        assert len(report.domain_scores) == 0

    def test_single_item_profiles(self):
        """Test profiles with single items."""
        config = EngineConfig(scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0))
        profile_a = UserProfile(user_id="a", songs=[
            SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        ])
        profile_b = UserProfile(user_id="b", songs=[
            SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        ])

        report = compute_compatibility(profile_a, profile_b, config)

        assert report.overall_score == 100.0

    def test_unicode_names(self):
        """Test handling of unicode in names."""
        config = EngineConfig(scoring=ScoringConfig(confidence_k=0.0, confidence_prior=100.0))
        profile_a = UserProfile(user_id="a", songs=[
            SongItem(name="歌曲", artists=["艺术家"], affinity="enthusiast")
        ])
        profile_b = UserProfile(user_id="b", songs=[
            SongItem(name="歌曲", artists=["艺术家"], affinity="enthusiast")
        ])

        report = compute_compatibility(profile_a, profile_b, config)

        assert report.overall_score == 100.0

    def test_very_long_lists(self):
        """Test performance with larger lists."""
        songs_a = [
            SongItem(name=f"Song {i}", artists=[f"Artist {i % 10}"], genres=["rock"], affinity="regular")
            for i in range(100)
        ]
        songs_b = [
            SongItem(name=f"Song {i}", artists=[f"Artist {i % 10}"], genres=["rock"], affinity="regular")
            for i in range(50, 150)
        ]

        profile_a = UserProfile(user_id="a", songs=songs_a)
        profile_b = UserProfile(user_id="b", songs=songs_b)

        report = compute_compatibility(profile_a, profile_b)

        assert 0.0 <= report.overall_score <= 100.0
        assert len(report.top_song_pairs) <= 20  # Limited to top 20


class TestConfigVariations:
    def test_disable_weight_normalization(self):
        """Test with weight normalization disabled."""
        config = EngineConfig(
            normalize_weights=False,
            domain_weights={
                MediaType.SONG: 0.5,
                MediaType.ARTIST: 0.5,
            }
        )

        profile_a = UserProfile(user_id="a", songs=[
            SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        ])
        profile_b = UserProfile(user_id="b", songs=[
            SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        ])
        # profile_b has no artists

        report = compute_compatibility(profile_a, profile_b, config)

        # With normalization disabled, artist domain still gets weight but score 0
        assert len(report.domain_scores) >= 1

    def test_ignore_empty_categories_false(self):
        """Test with ignore_empty_categories=False."""
        config = EngineConfig(
            ignore_empty_categories=False,
            domain_weights={
                MediaType.SONG: 0.5,
                MediaType.ARTIST: 0.5,
            }
        )

        profile_a = UserProfile(user_id="a", songs=[
            SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        ], artists=[
            ArtistItem(name="Artist", affinity="enthusiast")
        ])
        profile_b = UserProfile(user_id="b", songs=[
            SongItem(name="Song", artists=["Artist"], affinity="enthusiast")
        ], artists=[
            ArtistItem(name="Artist", affinity="enthusiast")
        ])

        report = compute_compatibility(profile_a, profile_b, config)

        # Both domains should appear in scores
        domains = {ds.domain for ds in report.domain_scores}
        assert MediaType.SONG in domains
        assert MediaType.ARTIST in domains


if __name__ == "__main__":
    pytest.main([__file__, "-v"])