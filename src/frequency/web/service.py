"""
Service layer for the Swipe Matcher web prototype.

Handles business logic: profile parsing, compatibility computation,
feed ranking, swipe processing, match creation.
"""

from __future__ import annotations

import json
from typing import Any

from .. import (
    CompatibilityReport,
    EngineConfig,
    ScoringConfig,
    UserProfile,
    compute_compatibility,
)
from .models import Database, create_database


class SwipeService:
    """Main service for swipe matcher operations."""

    def __init__(self, db: Database | None = None, config: EngineConfig | None = None):
        self.db = db or create_database()
        self.config = config or EngineConfig()

    def create_user(self, user_id: str, display_name: str) -> dict[str, Any]:
        """Create a new user."""
        user = self.db.create_user(user_id, display_name)
        return {"user_id": user.user_id, "display_name": user.display_name}

    def list_users(self) -> list[dict[str, Any]]:
        """List all users."""
        users = self.db.list_users()
        return [{"user_id": u.user_id, "display_name": u.display_name} for u in users]

    def get_user(self, user_id: str) -> dict[str, Any] | None:
        """Get user by ID."""
        user = self.db.get_user(user_id)
        if not user:
            return None
        return {"user_id": user.user_id, "display_name": user.display_name}

    def delete_user(self, user_id: str) -> bool:
        """Delete a user and all associated data."""
        return self.db.delete_user(user_id)

    def upsert_profile(self, user_id: str, profile_data: dict[str, Any]) -> dict[str, Any]:
        """Create or update a user's profile from form data."""
        # Convert form data to UserProfile
        profile = self._parse_profile_form(profile_data, user_id)
        profile_json = profile.model_dump_json()

        self.db.upsert_profile(user_id, profile_json)

        # Invalidate cached compatibilities for this user
        self._invalidate_cache_for_user(user_id)

        return {"user_id": user_id, "status": "saved"}

    def get_profile(self, user_id: str) -> dict[str, Any] | None:
        """Get user's profile as dict."""
        profile = self.db.get_profile(user_id)
        if not profile:
            return None
        return json.loads(profile.profile_json)

    def _parse_profile_form(self, data: dict[str, Any], user_id: str) -> UserProfile:
        """Parse form data into UserProfile."""
        # Category fields from form
        category_fields = {
            "games": "game",
            "movies": "movie",
            "tv_series": "tv_series",
            "ott_items": "ott_item",
            "books": "book",
            "youtube_channels": "youtube_channel",
            "artists": "artist",
            "albums": "album",
            "songs": "song",
            "interests": "interest",
            "hobbies": "hobby",
        }

        profile_dict = {"user_id": user_id, "display_name": data.get("display_name", user_id)}

        for field_key, media_type in category_fields.items():
            items = data.get(field_key, "")
            if items:
                parsed = self._parse_category_items(items, media_type)
                profile_dict[field_key] = parsed

        return UserProfile.model_validate(profile_dict)

    def _parse_category_items(self, items_str: str, media_type: str) -> list[dict[str, Any]]:
        """Parse comma-separated items with optional ratings: 'Hades:8, Elden Ring:10'."""
        items = []
        for part in items_str.split(","):
            part = part.strip()
            if not part:
                continue
            # Check for rating suffix :N or :N.N
            if ":" in part and part.rsplit(":", 1)[-1].replace(".", "", 1).isdigit():
                name, rating_str = part.rsplit(":", 1)
                try:
                    rating = float(rating_str)
                    affinity = self._rating_to_affinity(rating)
                except ValueError:
                    name = part
                    affinity = "regular"
            else:
                name = part
                affinity = "regular"

            item = {"name": name.strip(), "affinity": affinity}

            # Add media-specific fields
            if media_type == "song":
                if "|" in name:
                    song_name, artist = name.split("|", 1)
                    item["name"] = song_name.strip()
                    item["artists"] = [artist.strip()]
                else:
                    item["artists"] = ["Unknown Artist"]
            elif media_type == "album":
                if "|" in name:
                    album_name, artist = name.split("|", 1)
                    item["name"] = album_name.strip()
                    item["artist"] = artist.strip()  # AlbumItem requires artist field
                else:
                    item["artist"] = "Unknown Artist"
            # For other types, just name and affinity

            items.append(item)
        return items

    def _rating_to_affinity(self, rating: float) -> str:
        """Convert 1-10 rating to affinity level."""
        if rating >= 9:
            return "obsessed"
        elif rating >= 7:
            return "enthusiast"
        elif rating >= 5:
            return "regular"
        else:
            return "casual"

    def _invalidate_cache_for_user(self, user_id: str) -> None:
        """Invalidate all cached compatibilities involving this user."""
        # In SQLite, we could delete, but for simplicity we'll just let it recompute
        # when needed. For production, add a DELETE query here.
        pass

    def compute_compatibility(
        self, user_a_id: str, user_b_id: str, use_cache: bool = True
    ) -> CompatibilityReport | None:
        """Compute compatibility between two users."""
        # Check cache first
        if use_cache:
            cached = self.db.get_cached_compatibility(user_a_id, user_b_id)
            if cached:
                # Reconstruct report from cache (partial)
                return self._reconstruct_report_from_cache(user_a_id, user_b_id, cached)

        # Load profiles
        profile_a_data = self.db.get_profile(user_a_id)
        profile_b_data = self.db.get_profile(user_b_id)

        if not profile_a_data or not profile_b_data:
            return None

        profile_a = UserProfile.model_validate(json.loads(profile_a_data.profile_json))
        profile_b = UserProfile.model_validate(json.loads(profile_b_data.profile_json))

        # Compute
        report = compute_compatibility(profile_a, profile_b, self.config)

        # Cache the result
        self._cache_report(user_a_id, user_b_id, report)

        return report

    def _cache_report(self, user_a_id: str, user_b_id: str, report: CompatibilityReport) -> None:
        """Cache a compatibility report."""
        domain_scores = [
            {
                "domain": ds.domain.value,
                "score": ds.score,
                "confidence": ds.confidence,
                "weight": ds.weight,
                "shared_count": ds.shared_count,
                "total_a": ds.total_a,
                "total_b": ds.total_b,
                "top_shared_items": ds.top_shared_items,
                "distinctive_a": ds.distinctive_a,
                "distinctive_b": ds.distinctive_b,
                "entity_jaccard": ds.entity_jaccard,
                "tag_cosine": ds.tag_cosine,
                "n_union": ds.n_union,
            }
            for ds in report.domain_scores
        ]

        shared_items = report.top_shared_items

        song_pairs = [
            {
                "song_a": {"name": sp.song_a.name, "artists": sp.song_a.artists},
                "song_b": {"name": sp.song_b.name, "artists": sp.song_b.artists} if sp.song_b else None,
                "compatibility_score": sp.compatibility_score,
                "rank": sp.rank,
                "reason": sp.reason,
            }
            for sp in report.top_song_pairs
        ]

        self.db.cache_compatibility(
            user_a_id,
            user_b_id,
            report.overall_score,
            domain_scores,
            shared_items,
            song_pairs,
        )

    def _reconstruct_report_from_cache(
        self, user_a_id: str, user_b_id: str, cached
    ) -> CompatibilityReport:
        """Reconstruct a minimal CompatibilityReport from cache."""
        # This is a partial reconstruction for feed display
        # For full report, we'd need to recompute or store more
        from ..models import (
            AlbumItem,
            ArtistItem,
            AudioFeatures,
            BookItem,
            CompatibilityReport,
            DomainScore,
            GameItem,
            HobbyItem,
            InterestItem,
            MediaType,
            MovieItem,
            MatchBreakdown,
            OTTItem,
            SongCompatibilityResult,
            SongItem,
            TVSeriesItem,
            UserProfile,
            YouTubeChannelItem,
        )

        domain_scores = []
        for ds in cached.domain_scores:
            domain_scores.append(
                DomainScore(
                    domain=MediaType(ds["domain"]),
                    score=ds["score"],
                    adjusted_score=ds["score"],
                    confidence=ds["confidence"],
                    weight=ds["weight"],
                    weighted_score=ds["score"] * ds["weight"],
                    shared_count=ds["shared_count"],
                    total_a=ds["total_a"],
                    total_b=ds["total_b"],
                    top_shared_items=ds["top_shared_items"],
                    distinctive_a=ds["distinctive_a"],
                    distinctive_b=ds["distinctive_b"],
                    entity_jaccard=ds["entity_jaccard"],
                    tag_cosine=ds["tag_cosine"],
                    n_union=ds["n_union"],
                )
            )

        song_pairs = []
        for i, sp in enumerate(cached.song_pairs):
            song_a = SongItem(name=sp["song_a"]["name"], artists=sp["song_a"]["artists"])
            song_b = None
            if sp["song_b"]:
                song_b = SongItem(name=sp["song_b"]["name"], artists=sp["song_b"]["artists"])
            song_pairs.append(
                SongCompatibilityResult(
                    song_a=song_a,
                    song_b=song_b,
                    compatibility_score=sp["compatibility_score"],
                    match_breakdown=MatchBreakdown(),
                    reason=sp["reason"],
                    rank=sp["rank"],
                )
            )

        user_a = self.db.get_user(user_a_id)
        user_b = self.db.get_user(user_b_id)

        return CompatibilityReport(
            user_a_id=user_a_id,
            user_b_id=user_b_id,
            user_a_name=user_a.display_name if user_a else user_a_id,
            user_b_name=user_b.display_name if user_b else user_b_id,
            overall_score=cached.overall_score,
            domain_scores=domain_scores,
            song_compatibility_results=song_pairs,
            top_song_pairs=song_pairs,
            per_song_ratings_a=[],
            per_song_ratings_b=[],
            top_shared_items=cached.shared_items,
            complementary_items_a=[],
            complementary_items_b=[],
            shared_categories=[MediaType(ds["domain"]) for ds in cached.domain_scores],
            config_used={},
        )

    def get_feed(self, user_id: str, limit: int = 10) -> list[dict[str, Any]]:
        """Get next candidates for user's feed, ranked by compatibility."""
        candidates = self.db.get_feed_candidates(user_id, limit)

        results = []
        for target_id, score, domain_scores in candidates:
            target_user = self.db.get_user(target_id)
            if not target_user:
                continue

            # Get shared items from cached domain scores
            shared_items = []
            for ds in domain_scores:
                shared_items.extend(ds.get("top_shared_items", []))

            results.append(
                {
                    "user_id": target_id,
                    "display_name": target_user.display_name,
                    "compatibility_score": round(score, 1),
                    "domain_scores": domain_scores,
                    "shared_items": shared_items[:5],  # Top 5 shared items
                    "why": self._generate_why_text(domain_scores, shared_items[:3]),
                }
            )

        return results

    def _generate_why_text(self, domain_scores: list[dict], shared_items: list[str]) -> str:
        """Generate human-readable reason for compatibility."""
        if not domain_scores:
            return "No shared categories"

        reasons = []
        for ds in domain_scores:
            if ds.get("shared_count", 0) > 0:
                domain_name = ds.get("domain", "").replace("_", " ").title()
                reasons.append(f"{domain_name}: {ds['shared_count']} shared")

        if shared_items:
            reasons.append(f"Shared: {', '.join(shared_items)}")

        return "; ".join(reasons) if reasons else "Low compatibility"

    def swipe(self, swiper_id: str, target_id: str, direction: str) -> dict[str, Any]:
        """Record a swipe and check for match."""
        if swiper_id == target_id:
            raise ValueError("Cannot swipe on yourself")

        swipe = self.db.record_swipe(swiper_id, target_id, direction)

        result = {"swipe": {"id": swipe.id, "direction": swipe.direction}, "match": None}

        # If right swipe, check for mutual match
        if direction == "right":
            match = self.db.create_match_if_mutual(swiper_id, target_id)
            if match:
                result["match"] = {
                    "id": match.id,
                    "user_a_id": match.user_a_id,
                    "user_b_id": match.user_b_id,
                    "matched_at": match.matched_at.isoformat(),
                }

        return result

    def get_matches(self, user_id: str) -> list[dict[str, Any]]:
        """Get all matches for a user with compatibility info."""
        matches = self.db.get_matches_for_user(user_id)

        results = []
        for match in matches:
            other_id = match.user_b_id if match.user_a_id == user_id else match.user_a_id
            other_user = self.db.get_user(other_id)

            # Get compatibility (from cache or compute)
            report = self.compute_compatibility(user_id, other_id)

            results.append(
                {
                    "match_id": match.id,
                    "matched_at": match.matched_at.isoformat(),
                    "other_user": {
                        "user_id": other_id,
                        "display_name": other_user.display_name if other_user else other_id,
                    },
                    "compatibility_score": report.overall_score if report else 0,
                    "shared_items": report.top_shared_items[:5] if report else [],
                }
            )

        return results

    def get_compatibility_report(self, user_a_id: str, user_b_id: str) -> dict[str, Any] | None:
        """Get full compatibility report between two users."""
        report = self.compute_compatibility(user_a_id, user_b_id)
        if not report:
            return None

        return {
            "user_a": {"user_id": report.user_a_id, "display_name": report.user_a_name},
            "user_b": {"user_id": report.user_b_id, "display_name": report.user_b_name},
            "overall_score": report.overall_score,
            "domain_scores": [
                {
                    "domain": ds.domain.value,
                    "score": ds.score,
                    "confidence": ds.confidence,
                    "weight": ds.weight,
                    "shared_count": ds.shared_count,
                    "total_a": ds.total_a,
                    "total_b": ds.total_b,
                    "top_shared_items": ds.top_shared_items,
                    "distinctive_a": ds.distinctive_a,
                    "distinctive_b": ds.distinctive_b,
                }
                for ds in report.domain_scores
            ],
            "top_song_pairs": [
                {
                    "song_a": {"name": sp.song_a.name, "artists": sp.song_a.artists},
                    "song_b": {"name": sp.song_b.name, "artists": sp.song_b.artists} if sp.song_b else None,
                    "compatibility_score": sp.compatibility_score,
                    "rank": sp.rank,
                    "reason": sp.reason,
                }
                for sp in report.top_song_pairs
            ],
            "shared_items": report.top_shared_items,
            "complementary_a": report.complementary_items_a,
            "complementary_b": report.complementary_items_b,
        }

    def precompute_all_compatibilities(self) -> int:
        """Precompute compatibility scores for all user pairs."""
        users = self.db.list_users()
        if len(users) < 2:
            return 0

        profiles = {}
        for u in users:
            prof = self.db.get_profile(u.user_id)
            if prof:
                profiles[u.user_id] = UserProfile.model_validate(json.loads(prof.profile_json))

        computed = 0
        for i, user_a in enumerate(users):
            for user_b in users[i + 1 :]:
                if user_a.user_id in profiles and user_b.user_id in profiles:
                    if not self.db.get_cached_compatibility(user_a.user_id, user_b.user_id):
                        report = compute_compatibility(
                            profiles[user_a.user_id], profiles[user_b.user_id], self.config
                        )
                        self._cache_report(user_a.user_id, user_b.user_id, report)
                        computed += 1
        return computed


def create_service(db_path: str = "swipe_matcher.db", config: EngineConfig | None = None) -> SwipeService:
    """Factory function to create service instance."""
    db = create_database(db_path)
    return SwipeService(db, config)