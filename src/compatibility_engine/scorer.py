"""
Core compatibility scoring engine.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .config import DEFAULT_CONFIG, EngineConfig, ScoringConfig
from .models import (
    BaseItem,
    CompatibilityReport,
    DomainScore,
    MatchBreakdown,
    MediaType,
    SongCompatibilityResult,
    SongItem,
    UserProfile,
)
from .similarity import (
    compute_audio_similarity,
    compute_item_similarity,
    compute_song_similarity,
    cosine_similarity,
    fuzzy_name_match,
    jaccard_similarity,
)


@dataclass
class ScoredMatch:
    """Internal representation of a scored match between two items."""

    item_a: BaseItem
    item_b: BaseItem
    score: float
    breakdown: MatchBreakdown


class CompatibilityScorer:
    """
    Main scoring engine for computing compatibility between two user profiles.
    """

    def __init__(self, config: EngineConfig | None = None):
        self.config = config or DEFAULT_CONFIG
        self.scoring = self.config.scoring

    def compute_compatibility(
        self, profile_a: UserProfile, profile_b: UserProfile
    ) -> CompatibilityReport:
        """
        Compute full compatibility report between two profiles.
        """
        # Get normalized weights based on available categories
        cats_a = set(profile_a.non_empty_categories())
        cats_b = set(profile_b.non_empty_categories())
        shared_cats = cats_a & cats_b

        if self.config.ignore_empty_categories:
            weights = self.config.get_normalized_weights(cats_a, cats_b)
        else:
            weights = {
                cat: self.config.domain_weights.get(cat, 0.0)
                for cat in MediaType
            }

        domain_scores: list[DomainScore] = []
        all_shared_items: list[str] = []
        all_distinctive_a: list[str] = []
        all_distinctive_b: list[str] = []

        # Compute domain-level scores
        for domain in shared_cats:
            domain_score = self._score_domain(profile_a, profile_b, domain, weights.get(domain, 0.0))
            domain_scores.append(domain_score)
            all_shared_items.extend(domain_score.top_shared_items)
            all_distinctive_a.extend(domain_score.distinctive_a)
            all_distinctive_b.extend(domain_score.distinctive_b)

        # Compute overall score
        overall_score = self._compute_overall_score(domain_scores)

        # Compute song compatibility
        song_results = self._compute_song_compatibility(profile_a, profile_b)

        # Build report
        report = CompatibilityReport(
            user_a_id=profile_a.user_id,
            user_b_id=profile_b.user_id,
            user_a_name=profile_a.display_name,
            user_b_name=profile_b.display_name,
            overall_score=overall_score,
            domain_scores=domain_scores,
            song_compatibility_results=song_results.all_results,
            top_song_pairs=song_results.top_pairs,
            per_song_ratings_a=song_results.ratings_a,
            per_song_ratings_b=song_results.ratings_b,
            top_shared_items=all_shared_items[:20],
            complementary_items_a=all_distinctive_a[:20],
            complementary_items_b=all_distinctive_b[:20],
            shared_categories=list(shared_cats),
            config_used=self.config.to_dict(),
        )

        return report

    def _score_domain(
        self, profile_a: UserProfile, profile_b: UserProfile, domain: MediaType, weight: float
    ) -> DomainScore:
        """Score a single domain/category."""
        items_a = profile_a.get_items_by_type(domain)
        items_b = profile_b.get_items_by_type(domain)

        if not items_a or not items_b:
            return DomainScore(
                domain=domain,
                score=0.0,
                weight=weight,
                weighted_score=0.0,
                total_a=len(items_a),
                total_b=len(items_b),
            )

        # Compute all pairwise similarities
        matches: list[ScoredMatch] = []
        for item_a in items_a:
            best_match = self._find_best_match(item_a, items_b, domain)
            if best_match:
                matches.append(best_match)

        # Calculate domain score
        if not matches:
            score = 0.0
        else:
            # Weight by affinity
            total_weight = sum(m.item_a.affinity_weight + m.item_b.affinity_weight for m in matches)
            if total_weight > 0:
                score = sum(m.score * (m.item_a.affinity_weight + m.item_b.affinity_weight) for m in matches) / total_weight
            else:
                score = sum(m.score for m in matches) / len(matches)

        # Get shared and distinctive items
        matched_names_a = {m.item_a.name for m in matches}
        matched_names_b = {m.item_b.name for m in matches}

        all_names_a = {item.name for item in items_a}
        all_names_b = {item.name for item in items_b}

        shared = matched_names_a & matched_names_b
        distinctive_a = all_names_a - matched_names_a
        distinctive_b = all_names_b - matched_names_b

        return DomainScore(
            domain=domain,
            score=round(score, 1),
            weight=weight,
            weighted_score=round(score * weight, 1),
            shared_count=len(shared),
            total_a=len(items_a),
            total_b=len(items_b),
            top_shared_items=sorted(shared)[:10],
            distinctive_a=sorted(distinctive_a)[:10],
            distinctive_b=sorted(distinctive_b)[:10],
        )

    def _find_best_match(
        self, item_a: BaseItem, items_b: list[BaseItem], domain: MediaType
    ) -> ScoredMatch | None:
        """Find the best matching item in items_b for item_a."""
        best_score = 0.0
        best_item = None
        best_breakdown = None
        best_is_exact = False
        best_has_content_overlap = False

        for item_b in items_b:
            score, breakdown = self._score_item_pair(item_a, item_b, domain)
            is_exact = breakdown.exact_match

            # Check if this match has content overlap (not just affinity)
            # Fuzzy name match alone doesn't count as content overlap
            has_content_overlap = (
                breakdown.exact_match
                or breakdown.tag_overlap > 0
                or breakdown.genre_overlap > 0
                or breakdown.artist_overlap
                or breakdown.album_overlap
                or (breakdown.audio_similarity is not None and breakdown.audio_similarity > 0)
            )

            # Prefer matches with content overlap, then exact matches, then higher scores
            if has_content_overlap and not best_has_content_overlap:
                best_score = score
                best_item = item_b
                best_breakdown = breakdown
                best_is_exact = is_exact
                best_has_content_overlap = True
            elif has_content_overlap == best_has_content_overlap:
                if is_exact and not best_is_exact:
                    best_score = score
                    best_item = item_b
                    best_breakdown = breakdown
                    best_is_exact = True
                elif is_exact == best_is_exact and score > best_score:
                    best_score = score
                    best_item = item_b
                    best_breakdown = breakdown

        # Only return a match if it has content overlap (not just affinity bonus)
        if best_item and best_has_content_overlap:
            return ScoredMatch(item_a, best_item, best_score, best_breakdown)
        return None

    def _score_item_pair(
        self, item_a: BaseItem, item_b: BaseItem, domain: MediaType
    ) -> tuple[float, MatchBreakdown]:
        """Score a pair of items and return score + breakdown."""
        # Use song-specific scoring for songs
        if domain == MediaType.SONG and isinstance(item_a, SongItem) and isinstance(item_b, SongItem):
            return self._score_song_pair(item_a, item_b)

        # Generic item scoring
        sim = compute_item_similarity(item_a, item_b)
        breakdown = MatchBreakdown(
            exact_match=sim["exact_match"],
            fuzzy_match=sim["fuzzy_match"],
            shared_names=sim["shared_names"],
            tag_overlap=sim["tag_overlap"],
            genre_overlap=sim["genre_overlap"],
            affinity_bonus=sim["affinity_bonus"],
        )

        score = self._calculate_item_score(sim, domain)
        return score, breakdown

    def _score_song_pair(self, song_a: SongItem, song_b: SongItem) -> tuple[float, MatchBreakdown]:
        """Score a pair of songs with detailed breakdown."""
        sim = compute_song_similarity(song_a, song_b)

        breakdown = MatchBreakdown(
            exact_match=sim["exact_match"],
            fuzzy_match=sim["fuzzy_match"],
            shared_ids=sim["shared_ids"],
            shared_names=sim["shared_names"],
            tag_overlap=sim["tag_overlap"],
            genre_overlap=sim["genre_overlap"],
            audio_similarity=sim["audio_similarity"],
            artist_overlap=sim["artist_overlap"],
            album_overlap=sim["album_overlap"],
            affinity_bonus=sim["affinity_bonus"],
        )

        score = self._calculate_song_score(sim)
        return score, breakdown

    def _calculate_item_score(self, sim: dict[str, Any], domain: MediaType) -> float:
        """Calculate 0-100 score from similarity breakdown for generic items."""
        # Check if there's any meaningful content overlap
        has_content_overlap = (
            sim["exact_match"]
            or sim["fuzzy_match"]
            or sim.get("tag_overlap", 0) > 0
            or sim.get("genre_overlap", 0) > 0
        )

        if sim["exact_match"]:
            base_score = self.scoring.exact_match_score
        elif sim["fuzzy_match"]:
            # Scale fuzzy match score
            name_sim = max(sim.get("tag_overlap", 0), sim.get("genre_overlap", 0))
            base_score = self.scoring.fuzzy_match_min_score + (
                self.scoring.fuzzy_match_max_score - self.scoring.fuzzy_match_min_score
            ) * name_sim
        else:
            # Base score from tag/genre overlap
            tag_score = sim["tag_overlap"] * 100 * self.scoring.tag_overlap_weight
            genre_score = sim["genre_overlap"] * 100 * self.scoring.genre_overlap_weight
            base_score = tag_score + genre_score

        # Apply affinity bonus only if there's content overlap
        affinity_bonus = 0.0
        if has_content_overlap:
            affinity_bonus = sim["affinity_bonus"] * 100 * self.scoring.affinity_weight_factor

        return min(100.0, base_score + affinity_bonus)

    def _calculate_song_score(self, sim: dict[str, Any]) -> float:
        """Calculate 0-100 score from song similarity breakdown."""
        # Check if there's any meaningful content overlap
        has_content_overlap = (
            sim["exact_match"]
            or sim["fuzzy_match"]
            or sim["artist_overlap"]
            or sim["album_overlap"]
            or sim.get("genre_overlap", 0) > 0
            or sim.get("tag_overlap", 0) > 0
            or (sim.get("audio_similarity") is not None and sim["audio_similarity"] > 0)
        )

        if sim["exact_match"]:
            return self.scoring.exact_match_score

        score = 0.0

        # Artist overlap (strongest signal)
        if sim["artist_overlap"]:
            score += self.scoring.shared_artist_bonus

        # Album overlap
        if sim["album_overlap"]:
            score += self.scoring.shared_album_bonus

        # Fuzzy name match
        if sim["fuzzy_match"]:
            score += self.scoring.fuzzy_match_min_score

        # Genre/tag overlap
        score += sim["genre_overlap"] * 100 * self.scoring.song_genre_weight
        score += sim["tag_overlap"] * 100 * (1 - self.scoring.song_genre_weight)

        # Audio feature similarity
        if sim["audio_similarity"] is not None:
            audio_score = sim["audio_similarity"] * 100 * self.scoring.song_audio_weight
            score += audio_score
        else:
            # Redistribute audio weight to genre/artist if no audio features
            score += sim["genre_overlap"] * 100 * self.scoring.song_audio_weight

        # Affinity bonus only if there's content overlap
        if has_content_overlap:
            score += sim["affinity_bonus"] * 100 * self.scoring.affinity_weight_factor

        return min(100.0, score)

    def _compute_overall_score(self, domain_scores: list[DomainScore]) -> float:
        """Compute weighted overall score from domain scores."""
        if not domain_scores:
            return 0.0

        total_weight = sum(ds.weight for ds in domain_scores)
        if total_weight == 0:
            return sum(ds.score for ds in domain_scores) / len(domain_scores)

        weighted_sum = sum(ds.score * ds.weight for ds in domain_scores)
        return round(weighted_sum / total_weight, 1)

    def _compute_song_compatibility(
        self, profile_a: UserProfile, profile_b: UserProfile
    ) -> "SongCompatibilityResults":
        """Compute all song-level compatibility results."""
        songs_a = profile_a.songs
        songs_b = profile_b.songs

        results = SongCompatibilityResults()

        if not songs_a or not songs_b:
            # If one user has no songs, rate each song against empty taste
            for song in songs_a:
                results.ratings_a.append(self._rate_song_against_profile(song, profile_b, True))
            for song in songs_b:
                results.ratings_b.append(self._rate_song_against_profile(song, profile_a, False))
            return results

        # Pairwise song matching
        all_pairs: list[SongCompatibilityResult] = []

        for song_a in songs_a:
            best_match = None
            best_score = 0.0
            best_is_exact = False

            for song_b in songs_b:
                score, breakdown = self._score_song_pair(song_a, song_b)
                result = SongCompatibilityResult(
                    song_a=song_a,
                    song_b=song_b,
                    compatibility_score=round(score, 1),
                    match_breakdown=breakdown,
                    reason=self._generate_song_reason(breakdown, song_a, song_b),
                )
                all_pairs.append(result)

                is_exact = breakdown.exact_match
                # Prefer exact matches, then higher scores
                if is_exact and not best_is_exact:
                    best_score = score
                    best_match = result
                    best_is_exact = True
                elif is_exact == best_is_exact and score > best_score:
                    best_score = score
                    best_match = result

            # Per-song rating: how well does song_a fit user B's overall taste?
            rating = self._rate_song_against_profile(song_a, profile_b, True)
            results.ratings_a.append(rating)

            if best_match:
                results.all_results.append(best_match)

        for song_b in songs_b:
            rating = self._rate_song_against_profile(song_b, profile_a, False)
            results.ratings_b.append(rating)

        # Sort and rank
        results.all_results.sort(key=lambda r: r.compatibility_score, reverse=True)
        for i, r in enumerate(results.all_results):
            r.rank = i + 1

        results.top_pairs = results.all_results[:20]
        results.ratings_a.sort(key=lambda r: r.compatibility_score, reverse=True)
        results.ratings_b.sort(key=lambda r: r.compatibility_score, reverse=True)

        return results

    def _rate_song_against_profile(
        self, song: SongItem, profile: UserProfile, is_a: bool
    ) -> SongCompatibilityResult:
        """
        Rate how compatible a single song is with a user's overall taste profile.
        Considers their artists, albums, genres, and audio preferences.
        """
        # Collect profile's music taste signals
        profile_artists = set()
        profile_albums = set()
        profile_genres = set()
        profile_audio_vectors: list[list[float]] = []
        profile_affinity_weights: list[float] = []

        for s in profile.songs:
            profile_artists.update(a.lower().strip() for a in s.artists)
            if s.album:
                profile_albums.add(s.album.lower().strip())
            profile_genres.update(g.lower().strip() for g in s.genres)
            profile_genres.update(t.lower().strip() for t in s.tags)
            if s.audio_features and s.audio_features.has_features():
                profile_audio_vectors.append(s.audio_features.to_vector())
                profile_affinity_weights.append(s.affinity_weight)

        for alb in profile.albums:
            profile_albums.add(alb.name.lower().strip())
            profile_genres.update(g.lower().strip() for g in alb.genres)
            profile_genres.update(t.lower().strip() for t in alb.tags)

        for art in profile.artists:
            profile_artists.add(art.name.lower().strip())
            profile_genres.update(g.lower().strip() for g in art.genres)
            profile_genres.update(t.lower().strip() for t in art.tags)

        # Compute match signals
        song_artists = set(a.lower().strip() for a in song.artists)
        song_album = song.album.lower().strip() if song.album else None
        song_genres = set(g.lower().strip() for g in song.genres)
        song_genres.update(t.lower().strip() for t in song.tags)

        artist_overlap = len(song_artists & profile_artists) > 0
        album_overlap = song_album is not None and song_album in profile_albums
        genre_overlap = jaccard_similarity(song_genres, profile_genres)

        # Audio similarity to profile's average taste vector
        audio_sim = None
        if song.audio_features and song.audio_features.has_features() and profile_audio_vectors:
            song_vec = song.audio_features.to_vector()
            # Weighted average of profile vectors
            if profile_affinity_weights:
                total_w = sum(profile_affinity_weights)
                avg_vec = np.average(profile_audio_vectors, axis=0, weights=profile_affinity_weights)
            else:
                avg_vec = np.mean(profile_audio_vectors, axis=0)
            audio_sim = cosine_similarity(song_vec, avg_vec.tolist())

        # Build breakdown
        breakdown = MatchBreakdown(
            exact_match=False,
            fuzzy_match=False,
            artist_overlap=artist_overlap,
            album_overlap=album_overlap,
            tag_overlap=genre_overlap,
            genre_overlap=genre_overlap,
            audio_similarity=audio_sim,
            affinity_bonus=song.affinity_weight,
        )

        # Calculate score
        sim_dict = {
            "exact_match": False,
            "fuzzy_match": False,
            "artist_overlap": artist_overlap,
            "album_overlap": album_overlap,
            "genre_overlap": genre_overlap,
            "tag_overlap": genre_overlap,
            "audio_similarity": audio_sim,
            "affinity_bonus": song.affinity_weight,
        }
        score = self._calculate_song_score(sim_dict)

        # Generate reason
        reasons = []
        if artist_overlap:
            shared = song_artists & profile_artists
            reasons.append(f"shares artist(s): {', '.join(shared)}")
        if album_overlap:
            reasons.append(f"from album '{song.album}' in their library")
        if genre_overlap > 0.3:
            reasons.append(f"genre match ({genre_overlap:.0%} overlap)")
        if audio_sim is not None and audio_sim > 0.5:
            reasons.append(f"audio profile matches ({audio_sim:.0%} similar)")

        reason = "; ".join(reasons) if reasons else "limited overlap with their taste profile"

        return SongCompatibilityResult(
            song_a=song,
            song_b=None,
            compatibility_score=round(score, 1),
            match_breakdown=breakdown,
            reason=reason,
        )

    def _generate_song_reason(
        self, breakdown: MatchBreakdown, song_a: SongItem, song_b: SongItem
    ) -> str:
        """Generate human-readable reason for song match."""
        reasons = []

        if breakdown.exact_match:
            if breakdown.shared_ids:
                reasons.append(f"exact match ({', '.join(breakdown.shared_ids)})")
            else:
                reasons.append("exact track match")

        if breakdown.artist_overlap:
            reasons.append("shared artist")

        if breakdown.album_overlap:
            reasons.append("shared album")

        if breakdown.genre_overlap > 0.5:
            reasons.append(f"strong genre overlap ({breakdown.genre_overlap:.0%})")
        elif breakdown.genre_overlap > 0.2:
            reasons.append(f"moderate genre overlap ({breakdown.genre_overlap:.0%})")

        if breakdown.audio_similarity is not None:
            if breakdown.audio_similarity > 0.7:
                reasons.append(f"very similar audio profile ({breakdown.audio_similarity:.0%})")
            elif breakdown.audio_similarity > 0.4:
                reasons.append(f"similar audio profile ({breakdown.audio_similarity:.0%})")

        if breakdown.tag_overlap > 0.5:
            reasons.append(f"strong tag overlap ({breakdown.tag_overlap:.0%})")

        if not reasons:
            reasons.append("minimal direct overlap")

        return "; ".join(reasons)


@dataclass
class SongCompatibilityResults:
    """Container for all song compatibility results."""

    all_results: list[SongCompatibilityResult] = field(default_factory=list)
    top_pairs: list[SongCompatibilityResult] = field(default_factory=list)
    ratings_a: list[SongCompatibilityResult] = field(default_factory=list)
    ratings_b: list[SongCompatibilityResult] = field(default_factory=list)


def compute_compatibility(
    profile_a: UserProfile,
    profile_b: UserProfile,
    config: EngineConfig | None = None,
) -> CompatibilityReport:
    """
    Convenience function to compute compatibility between two profiles.
    """
    scorer = CompatibilityScorer(config)
    return scorer.compute_compatibility(profile_a, profile_b)