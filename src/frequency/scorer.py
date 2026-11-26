"""
Core compatibility scoring engine - Principled Algorithm Implementation.

Algorithm per domain:
1. Entity Resolution: Match items one-to-one (exact ID/normalized name first,
   then rapidfuzz above threshold, greedy best-first). Each item matches at most one.
2. Weighted Jaccard: w = affinity_weight (rating/10, default 0.5).
   J = sum(min(wA,wB)) / sum(max(wA,wB)) over union of matched/unmatched items.
3. Tag Similarity: Affinity-weighted tag vectors per user, IDF computed over both
   profiles' items (smoothed), cosine similarity C.
4. Domain Score: S = alpha * J + (1 - alpha) * C, alpha configurable (default 0.7).
5. Small-Sample Confidence: conf = n_union / (n_union + k), k configurable (default 3).
   S_adj = conf * S + (1 - conf) * prior. Report conf in output.

Overall: Weighted mean of S_adj over domains non-empty on BOTH sides,
weights renormalized.
"""

from __future__ import annotations

from dataclasses import dataclass, field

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
    compute_domain_score,
    compute_item_similarity,
    compute_song_similarity,
    cosine_similarity,
    fuzzy_name_match,
    jaccard_similarity,
    resolve_entities,
    weighted_jaccard,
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

        # Compute domain-level scores using principled algorithm
        for domain in shared_cats:
            domain_score = self._score_domain(profile_a, profile_b, domain, weights.get(domain, 0.0))
            domain_scores.append(domain_score)
            all_shared_items.extend(domain_score.top_shared_items)
            all_distinctive_a.extend(domain_score.distinctive_a)
            all_distinctive_b.extend(domain_score.distinctive_b)

        # Compute overall score (weighted mean of adjusted scores)
        overall_score = self._compute_overall_score(domain_scores)

        # Compute song compatibility (pairwise + per-song ratings)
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
        """Score a single domain/category using principled algorithm."""
        items_a = profile_a.get_items_by_type(domain)
        items_b = profile_b.get_items_by_type(domain)

        if not items_a or not items_b:
            return DomainScore(
                domain=domain,
                score=0.0,
                adjusted_score=0.0,
                confidence=0.0,
                weight=weight,
                weighted_score=0.0,
                total_a=len(items_a),
                total_b=len(items_b),
                entity_jaccard=0.0,
                tag_cosine=0.0,
                n_union=0,
            )

        # Use principled domain scoring
        result = compute_domain_score(
            items_a,
            items_b,
            self.scoring,
            default_weight=self.scoring.default_affinity_weight,
            alpha=self.scoring.domain_alpha,
        )

        # Extract matched/unmatched for shared/distinctive items
        matched_pairs = result["matched_pairs"]
        unmatched_a = result["unmatched_a"]
        unmatched_b = result["unmatched_b"]

        # Build shared items list (from matched pairs)
        shared_items = sorted({p[0].name for p in matched_pairs})[:10]

        # Distinctive items (unmatched)
        distinctive_a = sorted({item.name for item in unmatched_a})[:10]
        distinctive_b = sorted({item.name for item in unmatched_b})[:10]

        # Domain score (0-100) - RAW score, not adjusted toward prior
        raw_score = result["raw_score"]
        confidence = result["confidence"]

        return DomainScore(
            domain=domain,
            score=round(raw_score, 1),
            adjusted_score=round(raw_score, 1),  # Same as raw score (no prior adjustment)
            confidence=round(confidence, 3),
            weight=weight,
            weighted_score=round(raw_score * weight, 1),  # Weighted by raw score
            shared_count=len(matched_pairs),
            total_a=len(items_a),
            total_b=len(items_b),
            top_shared_items=shared_items,
            distinctive_a=distinctive_a,
            distinctive_b=distinctive_b,
            entity_jaccard=result["entity_jaccard"],
            tag_cosine=result["tag_cosine"],
            n_union=result["n_union"],
        )

    def _compute_overall_score(self, domain_scores: list[DomainScore]) -> float:
        """Compute weighted overall score from domain scores.

        Overall = weighted mean of raw domain scores, where each domain's weight
        is scaled by its confidence: effective_weight = domain_weight * confidence.
        This way low-confidence domains contribute less to the overall score.
        """
        if not domain_scores:
            return 0.0

        # Use raw scores, weighted by domain_weight * confidence
        total_effective_weight = sum(ds.weight * ds.confidence for ds in domain_scores)
        if total_effective_weight == 0:
            # Fallback: equal weight if all confidences are 0
            return sum(ds.score for ds in domain_scores) / len(domain_scores)

        weighted_sum = sum(ds.score * ds.weight * ds.confidence for ds in domain_scores)
        return round(weighted_sum / total_effective_weight, 1)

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

        # Pairwise song matching using entity resolution
        matched_pairs, _, _ = resolve_entities(songs_a, songs_b, self.scoring)

        # Build match lookup using id() for hashability
        match_lookup = {id(p[0]): p[1] for p in matched_pairs}
        matched_a_ids = {id(p[0]) for p in matched_pairs}
        matched_b_ids = {id(p[1]) for p in matched_pairs}

        all_pairs: list[SongCompatibilityResult] = []

        # Process each song in A
        for song_a in songs_a:
            # Find best match (from entity resolution)
            song_b = match_lookup.get(id(song_a))

            if song_b:
                # Matched pair - compute detailed similarity
                score, breakdown = self._score_song_pair(song_a, song_b)
                result = SongCompatibilityResult(
                    song_a=song_a,
                    song_b=song_b,
                    compatibility_score=round(score, 1),
                    match_breakdown=breakdown,
                    reason=self._generate_song_reason(breakdown, song_a, song_b),
                )
                all_pairs.append(result)
            else:
                # Unmatched - score against profile B's taste
                rating = self._rate_song_against_profile(song_a, profile_b, True)
                results.ratings_a.append(rating)
                # Also add as a pair with None for song_b
                result = SongCompatibilityResult(
                    song_a=song_a,
                    song_b=None,
                    compatibility_score=rating.compatibility_score,
                    match_breakdown=rating.match_breakdown,
                    reason=rating.reason,
                )
                all_pairs.append(result)

        # Process songs in B that weren't matched (for per-song ratings)
        for song_b in songs_b:
            # Check if this song was already matched
            is_matched = id(song_b) in matched_b_ids
            if not is_matched:
                rating = self._rate_song_against_profile(song_b, profile_a, False)
                results.ratings_b.append(rating)

        # Also add ratings for matched songs in A against B's overall taste
        for song_a in songs_a:
            if id(song_a) in matched_a_ids:
                rating = self._rate_song_against_profile(song_a, profile_b, True)
                results.ratings_a.append(rating)

        for song_b in songs_b:
            is_matched = any(p[1] is song_b for p in matched_pairs)
            if is_matched:
                rating = self._rate_song_against_profile(song_b, profile_a, False)
                results.ratings_b.append(rating)

        # Sort and rank
        all_pairs.sort(key=lambda r: r.compatibility_score, reverse=True)
        for i, r in enumerate(all_pairs):
            r.rank = i + 1

        results.all_results = all_pairs
        results.top_pairs = all_pairs[:20]
        results.ratings_a.sort(key=lambda r: r.compatibility_score, reverse=True)
        results.ratings_b.sort(key=lambda r: r.compatibility_score, reverse=True)

        return results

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

    def _calculate_song_score(self, sim: dict[str, Any]) -> float:
        """Calculate 0-100 score from song similarity breakdown (legacy for pairwise)."""
        # For pairwise song matches, use exact match = 100, otherwise weighted combination
        if sim["exact_match"]:
            return self.scoring.exact_match_score

        # Non-exact: use principled combination of signals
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
            # Redistribute audio weight to genre if no audio features
            score += sim["genre_overlap"] * 100 * self.scoring.song_audio_weight

        # Affinity bonus
        score += sim["affinity_bonus"] * 100 * self.scoring.affinity_weight_factor

        # Cap non-exact matches
        return min(self.scoring.max_non_exact_score, score)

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
            if profile_affinity_weights:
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

        # Calculate score using legacy method for per-song ratings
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