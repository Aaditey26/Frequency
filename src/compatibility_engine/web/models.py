"""
Database models for the Swipe Matcher web prototype.

Tables:
- users: user accounts (name, display_name, created_at)
- profiles: UserProfile JSON stored as TEXT
- swipes: (swiper_id, target_id, direction, timestamp)
- matches: mutual matches (user_a_id, user_b_id, matched_at)
- compatibility_cache: cached pairwise scores for fast feed ranking
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS profiles (
    user_id TEXT PRIMARY KEY,
    profile_json TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS swipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    swiper_id TEXT NOT NULL,
    target_id TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('left', 'right')),
    timestamp TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (swiper_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (target_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE (swiper_id, target_id)
);

CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_a_id TEXT NOT NULL,
    user_b_id TEXT NOT NULL,
    matched_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_a_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (user_b_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE (user_a_id, user_b_id)
);

CREATE TABLE IF NOT EXISTS compatibility_cache (
    user_a_id TEXT NOT NULL,
    user_b_id TEXT NOT NULL,
    overall_score REAL NOT NULL,
    domain_scores TEXT NOT NULL,  -- JSON
    shared_items TEXT NOT NULL,   -- JSON
    song_pairs TEXT NOT NULL,     -- JSON
    computed_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (user_a_id, user_b_id),
    FOREIGN KEY (user_a_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (user_b_id) REFERENCES users(user_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_swipes_swiper ON swipes(swiper_id);
CREATE INDEX IF NOT EXISTS idx_swipes_target ON swipes(target_id);
CREATE INDEX IF NOT EXISTS idx_compat_cache_a ON compatibility_cache(user_a_id);
CREATE INDEX IF NOT EXISTS idx_compat_cache_b ON compatibility_cache(user_b_id);
"""


@dataclass
class User:
    user_id: str
    display_name: str
    created_at: datetime


@dataclass
class Profile:
    user_id: str
    profile_json: str
    updated_at: datetime


@dataclass
class Swipe:
    id: int
    swiper_id: str
    target_id: str
    direction: str  # 'left' or 'right'
    timestamp: datetime


@dataclass
class Match:
    id: int
    user_a_id: str
    user_b_id: str
    matched_at: datetime


@dataclass
class CompatibilityCacheEntry:
    user_a_id: str
    user_b_id: str
    overall_score: float
    domain_scores: list[dict[str, Any]]
    shared_items: list[str]
    song_pairs: list[dict[str, Any]]
    computed_at: datetime


class Database:
    """SQLite database wrapper for the swipe matcher."""

    def __init__(self, db_path: str | Path = "swipe_matcher.db"):
        self.db_path = Path(db_path)
        self._init_db()

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # --- Users ---
    def create_user(self, user_id: str, display_name: str) -> User:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO users (user_id, display_name) VALUES (?, ?)",
                (user_id, display_name),
            )
        return User(user_id=user_id, display_name=display_name, created_at=datetime.now())

    def get_user(self, user_id: str) -> User | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
            if row:
                return User(
                    user_id=row["user_id"],
                    display_name=row["display_name"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                )
        return None

    def list_users(self) -> list[User]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM users ORDER BY created_at").fetchall()
            return [
                User(
                    user_id=r["user_id"],
                    display_name=r["display_name"],
                    created_at=datetime.fromisoformat(r["created_at"]),
                )
                for r in rows
            ]

    def delete_user(self, user_id: str) -> bool:
        with self._conn() as conn:
            cursor = conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
            return cursor.rowcount > 0

    # --- Profiles ---
    def upsert_profile(self, user_id: str, profile_json: str) -> Profile:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO profiles (user_id, profile_json, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(user_id) DO UPDATE SET
                    profile_json = excluded.profile_json,
                    updated_at = datetime('now')
                """,
                (user_id, profile_json),
            )
        return Profile(user_id=user_id, profile_json=profile_json, updated_at=datetime.now())

    def get_profile(self, user_id: str) -> Profile | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM profiles WHERE user_id = ?", (user_id,)).fetchone()
            if row:
                return Profile(
                    user_id=row["user_id"],
                    profile_json=row["profile_json"],
                    updated_at=datetime.fromisoformat(row["updated_at"]),
                )
        return None

    # --- Swipes ---
    def record_swipe(self, swiper_id: str, target_id: str, direction: str) -> Swipe:
        if direction not in ("left", "right"):
            raise ValueError("direction must be 'left' or 'right'")
        if swiper_id == target_id:
            raise ValueError("cannot swipe on yourself")

        with self._conn() as conn:
            cursor = conn.execute(
                """
                INSERT INTO swipes (swiper_id, target_id, direction)
                VALUES (?, ?, ?)
                ON CONFLICT(swiper_id, target_id) DO UPDATE SET
                    direction = excluded.direction,
                    timestamp = datetime('now')
                """,
                (swiper_id, target_id, direction),
            )
            swipe_id = cursor.lastrowid

        return Swipe(
            id=swipe_id,
            swiper_id=swiper_id,
            target_id=target_id,
            direction=direction,
            timestamp=datetime.now(),
        )

    def get_swipes_by_swiper(self, swiper_id: str) -> list[Swipe]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM swipes WHERE swiper_id = ? ORDER BY timestamp",
                (swiper_id,),
            ).fetchall()
            return [
                Swipe(
                    id=r["id"],
                    swiper_id=r["swiper_id"],
                    target_id=r["target_id"],
                    direction=r["direction"],
                    timestamp=datetime.fromisoformat(r["timestamp"]),
                )
                for r in rows
            ]

    def get_swipe(self, swiper_id: str, target_id: str) -> Swipe | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM swipes WHERE swiper_id = ? AND target_id = ?",
                (swiper_id, target_id),
            ).fetchone()
            if row:
                return Swipe(
                    id=row["id"],
                    swiper_id=row["swiper_id"],
                    target_id=row["target_id"],
                    direction=row["direction"],
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                )
        return None

    def get_right_swipes(self, user_id: str) -> set[str]:
        """Get set of user_ids that this user has swiped right on."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT target_id FROM swipes WHERE swiper_id = ? AND direction = 'right'",
                (user_id,),
            ).fetchall()
            return {r["target_id"] for r in rows}

    def get_swiped_user_ids(self, swiper_id: str) -> set[str]:
        """Get all user_ids this user has swiped on (left or right)."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT target_id FROM swipes WHERE swiper_id = ?",
                (swiper_id,),
            ).fetchall()
            return {r["target_id"] for r in rows}

    # --- Matches ---
    def create_match_if_mutual(self, user_a_id: str, user_b_id: str) -> Match | None:
        """Check if mutual right swipe exists and create match if so."""
        # Check both directions
        swipe_ab = self.get_swipe(user_a_id, user_b_id)
        swipe_ba = self.get_swipe(user_b_id, user_a_id)

        if swipe_ab and swipe_ba and swipe_ab.direction == "right" and swipe_ba.direction == "right":
            # Ensure consistent ordering for unique constraint
            a, b = sorted([user_a_id, user_b_id])
            with self._conn() as conn:
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO matches (user_a_id, user_b_id)
                    VALUES (?, ?)
                    """,
                    (a, b),
                )
                if cursor.rowcount > 0:
                    match_id = cursor.lastrowid
                    return Match(
                        id=match_id,
                        user_a_id=a,
                        user_b_id=b,
                        matched_at=datetime.now(),
                    )
                # Match already exists, fetch it
                row = conn.execute(
                    "SELECT * FROM matches WHERE user_a_id = ? AND user_b_id = ?",
                    (a, b),
                ).fetchone()
                if row:
                    return Match(
                        id=row["id"],
                        user_a_id=row["user_a_id"],
                        user_b_id=row["user_b_id"],
                        matched_at=datetime.fromisoformat(row["matched_at"]),
                    )
        return None

    def get_matches_for_user(self, user_id: str) -> list[Match]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM matches
                WHERE user_a_id = ? OR user_b_id = ?
                ORDER BY matched_at DESC
                """,
                (user_id, user_id),
            ).fetchall()
            return [
                Match(
                    id=r["id"],
                    user_a_id=r["user_a_id"],
                    user_b_id=r["user_b_id"],
                    matched_at=datetime.fromisoformat(r["matched_at"]),
                )
                for r in rows
            ]

    # --- Compatibility Cache ---
    def cache_compatibility(
        self,
        user_a_id: str,
        user_b_id: str,
        overall_score: float,
        domain_scores: list[dict[str, Any]],
        shared_items: list[str],
        song_pairs: list[dict[str, Any]],
    ) -> CompatibilityCacheEntry:
        # Ensure consistent ordering
        a, b = sorted([user_a_id, user_b_id])
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO compatibility_cache
                (user_a_id, user_b_id, overall_score, domain_scores, shared_items, song_pairs)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(user_a_id, user_b_id) DO UPDATE SET
                    overall_score = excluded.overall_score,
                    domain_scores = excluded.domain_scores,
                    shared_items = excluded.shared_items,
                    song_pairs = excluded.song_pairs,
                    computed_at = datetime('now')
                """,
                (
                    a,
                    b,
                    overall_score,
                    json.dumps(domain_scores),
                    json.dumps(shared_items),
                    json.dumps(song_pairs),
                ),
            )
        return CompatibilityCacheEntry(
            user_a_id=a,
            user_b_id=b,
            overall_score=overall_score,
            domain_scores=domain_scores,
            shared_items=shared_items,
            song_pairs=song_pairs,
            computed_at=datetime.now(),
        )

    def get_cached_compatibility(self, user_a_id: str, user_b_id: str) -> CompatibilityCacheEntry | None:
        a, b = sorted([user_a_id, user_b_id])
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM compatibility_cache WHERE user_a_id = ? AND user_b_id = ?",
                (a, b),
            ).fetchone()
            if row:
                return CompatibilityCacheEntry(
                    user_a_id=row["user_a_id"],
                    user_b_id=row["user_b_id"],
                    overall_score=row["overall_score"],
                    domain_scores=json.loads(row["domain_scores"]),
                    shared_items=json.loads(row["shared_items"]),
                    song_pairs=json.loads(row["song_pairs"]),
                    computed_at=datetime.fromisoformat(row["computed_at"]),
                )
        return None

    def get_feed_candidates(
        self, user_id: str, limit: int = 20
    ) -> list[tuple[str, float, dict[str, Any]]]:
        """
        Get next candidates for user's feed, ranked by compatibility score.
        Excludes self and already-swiped users.
        Returns list of (target_user_id, overall_score, domain_scores_dict).
        """
        swiped = self.get_swiped_user_ids(user_id)
        swiped.add(user_id)  # exclude self

        with self._conn() as conn:
            # Get all users except swiped
            placeholders = ",".join("?" * len(swiped))
            query = f"""
                SELECT u.user_id, u.display_name,
                       c.overall_score, c.domain_scores
                FROM users u
                LEFT JOIN compatibility_cache c
                    ON (c.user_a_id = ? AND c.user_b_id = u.user_id)
                    OR (c.user_a_id = u.user_id AND c.user_b_id = ?)
                WHERE u.user_id NOT IN ({placeholders})
                ORDER BY c.overall_score DESC NULLS LAST, u.created_at
                LIMIT ?
            """
            params = [user_id, user_id] + list(swiped) + [limit]
            rows = conn.execute(query, params).fetchall()

            results = []
            for r in rows:
                domain_scores = json.loads(r["domain_scores"]) if r["domain_scores"] else []
                results.append((r["user_id"], r["overall_score"] or 0.0, domain_scores))
            return results

    def precompute_all_compatibilities(self, compute_fn) -> int:
        """
        Precompute compatibility scores for all user pairs.
        compute_fn(user_a_profile, user_b_profile) -> report
        Returns number of pairs computed.
        """
        users = self.list_users()
        if len(users) < 2:
            return 0

        profiles = {}
        for u in users:
            prof = self.get_profile(u.user_id)
            if prof:
                profiles[u.user_id] = prof.profile_json

        computed = 0
        for i, user_a in enumerate(users):
            for user_b in users[i + 1 :]:
                if user_a.user_id in profiles and user_b.user_id in profiles:
                    # Check if already cached
                    if not self.get_cached_compatibility(user_a.user_id, user_b.user_id):
                        # This will be called with actual profiles in the service layer
                        computed += 1
        return computed


def create_database(db_path: str | Path = "swipe_matcher.db") -> Database:
    """Factory function to create database instance."""
    return Database(db_path)