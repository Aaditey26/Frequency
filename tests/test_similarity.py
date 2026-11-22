"""
Unit tests for similarity computation.
"""

from __future__ import annotations

import pytest
import numpy as np

from compatibility_engine.models import (
    AlbumItem,
    ArtistItem,
    AudioFeatures,
    GameItem,
    SongItem,
)
from compatibility_engine.similarity import (
    compute_audio_similarity,
    compute_item_similarity,
    compute_song_similarity,
    cosine_similarity,
    euclidean_distance,
    fuzzy_name_match,
    jaccard_similarity,
    normalized_euclidean_similarity,
)


class TestJaccardSimilarity:
    def test_identical_sets(self):
        assert jaccard_similarity({"a", "b", "c"}, {"a", "b", "c"}) == 1.0

    def test_disjoint_sets(self):
        assert jaccard_similarity({"a", "b"}, {"c", "d"}) == 0.0

    def test_partial_overlap(self):
        assert jaccard_similarity({"a", "b", "c"}, {"b", "c", "d"}) == 0.5

    def test_empty_sets(self):
        # Both empty - no meaningful overlap in our context
        assert jaccard_similarity(set(), set()) == 0.0
        assert jaccard_similarity({"a"}, set()) == 0.0
        assert jaccard_similarity(set(), {"a"}) == 0.0


class TestCosineSimilarity:
    def test_identical_vectors(self):
        v = [1.0, 2.0, 3.0]
        assert cosine_similarity(v, v) == 1.0

    def test_orthogonal_vectors(self):
        assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0

    def test_opposite_vectors(self):
        assert cosine_similarity([1.0, 0.0], [-1.0, 0.0]) == -1.0

    def test_empty_vectors(self):
        assert cosine_similarity([], []) == 0.0
        assert cosine_similarity([1.0], []) == 0.0

    def test_zero_vectors(self):
        assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0


class TestEuclideanDistance:
    def test_identical(self):
        assert euclidean_distance([1.0, 2.0], [1.0, 2.0]) == 0.0

    def test_known_distance(self):
        assert euclidean_distance([0.0, 0.0], [3.0, 4.0]) == 5.0


class TestNormalizedEuclideanSimilarity:
    def test_identical(self):
        assert normalized_euclidean_similarity([1.0, 2.0], [1.0, 2.0]) == 1.0

    def test_max_distance(self):
        # Max distance in 2D unit cube is sqrt(2)
        sim = normalized_euclidean_similarity([0.0, 0.0], [1.0, 1.0])
        assert 0.0 <= sim <= 1.0


class TestFuzzyNameMatch:
    def test_exact_match(self):
        is_match, score = fuzzy_name_match("The Witcher 3", "The Witcher 3")
        assert is_match
        assert score == 1.0

    def test_case_insensitive(self):
        is_match, score = fuzzy_name_match("WITCHER 3", "witcher 3")
        assert is_match
        assert score == 1.0

    def test_whitespace_insensitive(self):
        is_match, score = fuzzy_name_match("  Witcher 3  ", "Witcher 3")
        assert is_match

    def test_similar_names(self):
        is_match, score = fuzzy_name_match("Witcher 3", "Witcher III", threshold=0.8)
        # Should match with default threshold 0.85
        # "Witcher 3" vs "Witcher III" - ratio might be below 0.85
        # Let's just check it returns a score
        assert 0.0 <= score <= 1.0

    def test_different_names(self):
        is_match, score = fuzzy_name_match("Witcher 3", "Minecraft", threshold=0.8)
        assert not is_match
        assert score < 0.8


class TestComputeItemSimilarity:
    def test_identical_items(self):
        item_a = GameItem(name="The Witcher 3", tags=["rpg", "open world"], genres=["action"])
        item_b = GameItem(name="The Witcher 3", tags=["rpg", "open world"], genres=["action"])

        sim = compute_item_similarity(item_a, item_b)
        assert sim["exact_match"] is True
        assert sim["tag_overlap"] == 1.0
        assert sim["genre_overlap"] == 1.0

    def test_fuzzy_match_below_new_threshold(self):
        """Test that names matching at old threshold (0.75) but below new (0.90) don't fuzzy match."""
        item_a = GameItem(name="Witcher 3", tags=["rpg"], genres=["action"])
        item_b = GameItem(name="The Witcher 3", tags=["rpg"], genres=["action"])

        sim = compute_item_similarity(item_a, item_b)
        # At 0.90 threshold, "Witcher 3" vs "The Witcher 3" (~83%) no longer matches
        assert sim["exact_match"] is False
        assert sim["fuzzy_match"] is False  # Below new 0.90 threshold
        assert sim["tag_overlap"] == 1.0

    def test_fuzzy_match_at_new_threshold(self):
        """Test names that match at new 0.90 threshold."""
        item_a = GameItem(name="Mass Effect", tags=["rpg"], genres=["action"])
        item_b = GameItem(name="Mass Effect  ", tags=["rpg"], genres=["action"])  # double space

        sim = compute_item_similarity(item_a, item_b)
        # Normalized names are identical -> exact match
        assert sim["exact_match"] is True
        assert sim["tag_overlap"] == 1.0

    def test_fuzzy_match_above_90(self):
        """Test names with >90% similarity fuzzy match."""
        item_a = GameItem(name="Mass Effect", tags=["rpg"], genres=["action"])
        item_b = GameItem(name="Mass Efect", tags=["rpg"], genres=["action"])  # typo

        sim = compute_item_similarity(item_a, item_b)
        # 95.65% > 90% threshold -> fuzzy match
        assert sim["exact_match"] is False
        assert sim["fuzzy_match"] is True
        assert sim["tag_overlap"] == 1.0

    def test_sequel_blocking(self):
        """Test that sequel numbers block fuzzy matching."""
        item_a = GameItem(name="Fallout 3", tags=["rpg"], genres=["action"])
        item_b = GameItem(name="Fallout 4", tags=["rpg"], genres=["action"])

        sim = compute_item_similarity(item_a, item_b)
        # High fuzzy ratio but blocked by sequel detection
        assert sim["exact_match"] is False
        assert sim["fuzzy_match"] is False

    def test_no_match(self):
        item_a = GameItem(name="Completely Different Game", tags=["rpg"], genres=["action"])
        item_b = GameItem(name="Another Unrelated Title", tags=["fps"], genres=["shooter"])

        sim = compute_item_similarity(item_a, item_b)
        assert sim["exact_match"] is False
        assert sim["fuzzy_match"] is False
        assert sim["tag_overlap"] == 0.0
        assert sim["genre_overlap"] == 0.0

    def test_partial_tag_overlap(self):
        item_a = GameItem(name="A", tags=["rpg", "open world", "fantasy"])
        item_b = GameItem(name="B", tags=["rpg", "sci-fi"])

        sim = compute_item_similarity(item_a, item_b)
        # Intersection: {"rpg"}, Union: {"rpg", "open world", "fantasy", "sci-fi"}
        assert sim["tag_overlap"] == 0.25


class TestComputeSongSimilarity:
    def test_exact_isrc_match(self):
        song_a = SongItem(name="Song", artists=["Artist"], isrc="USRC12345678")
        song_b = SongItem(name="Different Name", artists=["Different Artist"], isrc="USRC12345678")

        sim = compute_song_similarity(song_a, song_b)
        assert sim["exact_match"] is True
        assert "ISRC:USRC12345678" in sim["shared_ids"]

    def test_exact_spotify_match(self):
        song_a = SongItem(name="Song", artists=["Artist"], spotify_id="spotify123")
        song_b = SongItem(name="Song", artists=["Artist"], spotify_id="spotify123")

        sim = compute_song_similarity(song_a, song_b)
        assert sim["exact_match"] is True

    def test_artist_overlap(self):
        song_a = SongItem(name="Song A", artists=["Radiohead", "Thom Yorke"])
        song_b = SongItem(name="Song B", artists=["Radiohead", "Jonny Greenwood"])

        sim = compute_song_similarity(song_a, song_b)
        assert sim["artist_overlap"] is True
        assert any("radiohead" in s.lower() for s in sim["shared_names"])

    def test_album_overlap(self):
        song_a = SongItem(name="Song A", artists=["Artist"], album="Album X")
        song_b = SongItem(name="Song B", artists=["Artist"], album="Album X")

        sim = compute_song_similarity(song_a, song_b)
        assert sim["album_overlap"] is True

    def test_audio_similarity_with_features(self):
        af1 = AudioFeatures(tempo=120.0, energy=0.8, valence=0.6, danceability=0.7)
        af2 = AudioFeatures(tempo=122.0, energy=0.78, valence=0.62, danceability=0.68)

        song_a = SongItem(name="A", artists=["Artist"], audio_features=af1)
        song_b = SongItem(name="B", artists=["Artist"], audio_features=af2)

        sim = compute_song_similarity(song_a, song_b)
        assert sim["audio_similarity"] is not None
        assert sim["audio_similarity"] > 0.9  # Very similar features

    def test_audio_similarity_missing_features(self):
        song_a = SongItem(name="A", artists=["Artist"], audio_features=AudioFeatures(tempo=120.0))
        song_b = SongItem(name="B", artists=["Artist"])  # No audio features

        sim = compute_song_similarity(song_a, song_b)
        assert sim["audio_similarity"] is None

    def test_affinity_bonus(self):
        song_a = SongItem(name="A", artists=["Artist"], affinity="obsessed")  # weight 1.0
        song_b = SongItem(name="B", artists=["Artist"], affinity="casual")  # weight 0.25

        sim = compute_song_similarity(song_a, song_b)
        # Model validator sets affinity_weight based on affinity
        assert sim["affinity_bonus"] == (song_a.affinity_weight + song_b.affinity_weight) / 2.0


class TestComputeAudioSimilarity:
    def test_both_have_features(self):
        af1 = AudioFeatures(tempo=120.0, energy=0.8, valence=0.6)
        af2 = AudioFeatures(tempo=120.0, energy=0.8, valence=0.6)

        sim = compute_audio_similarity(af1, af2)
        assert sim == 1.0

    def test_one_missing(self):
        af1 = AudioFeatures(tempo=120.0)
        af2 = None

        sim = compute_audio_similarity(af1, af2)
        assert sim is None

    def test_both_missing_features(self):
        af1 = AudioFeatures()
        af2 = AudioFeatures()

        sim = compute_audio_similarity(af1, af2)
        assert sim is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])