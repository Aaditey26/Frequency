"""
MULTI-DIMENSIONAL COMPATIBILITY & DISCOVERY ENGINE
=================================================

Single-file Python IDLE application.
Python 3.9+ recommended. Uses only the standard library.
Optional: matplotlib for radar charts (install with: py -m pip install matplotlib)

Features
--------
- SQLite user/profile storage
- Interactive profile questionnaire and editing
- 10 category compatibility engine based on the supplied specification
- Mutual preference weighting
- Shared-interest and difference analysis
- Discovery recommendations
- Multi-profile comparison and ranking
- Compatibility challenge
- Confidence / data-completeness indicator
- Comparison history
- CSV and JSON export
- Text compatibility reports
- Optional Tkinter graphical interface
- Console mode fallback

Run in IDLE: open this file, press F5, then choose the GUI or console mode.
This is an interest-similarity tool, not a measure of friendship, personality,
relationship quality, or a prediction of human behaviour.
"""

import csv
import json
import math
import os
import random
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

APP_NAME = "Multi-Dimensional Compatibility Engine"
DB_FILE = Path(__file__).with_name("compatibility_data.db")
EXPORT_DIR = Path(__file__).with_name("compatibility_exports")

CATEGORIES = [
    "Music Artists", "Album Depth", "Movie Taste", "OTT Shows",
    "TV Series", "Hobbies", "Sports", "Gaming Ecosystem",
    "Multiplayer", "Board Games"
]

# Questions are intentionally simple and editable. List answers are comma-separated.
PROFILE_FIELDS = [
    ("music_artists", "Favourite music artists (comma-separated)", "e.g. Taylor Swift, The Weeknd"),
    ("albums", "Favourite albums (comma-separated)", "e.g. Midnights, After Hours"),
    ("album_depth", "How deeply do you explore albums? (0-1)", "0.0 to 1.0"),
    ("movie_genres", "Favourite movie genres (comma-separated)", "e.g. thriller, sci-fi, drama"),
    ("movie_directors", "Favourite movie directors (comma-separated)", "e.g. Christopher Nolan"),
    ("movie_studios", "Favourite movie studios (comma-separated)", "e.g. A24, Pixar"),
    ("ott_platforms", "OTT platforms you use (comma-separated)", "e.g. Netflix, Prime Video"),
    ("weekly_watch_hours", "Hours of OTT viewing per week", "e.g. 5"),
    ("tv_genres", "Favourite TV genres (comma-separated)", "e.g. comedy, mystery"),
    ("tv_universes", "Favourite TV universes/franchises (comma-separated)", "e.g. Sherlock, Star Wars"),
    ("tv_pace", "Preferred TV release pace", "binge / weekly / either"),
    ("hobbies", "Hobbies (comma-separated)", "e.g. photography, cooking, reading"),
    ("sports_played", "Sports you play (comma-separated)", "e.g. tennis, football"),
    ("sports_followed", "Sports/teams you follow (comma-separated)", "e.g. F1, Barcelona"),
    ("gaming_hardware", "Gaming hardware/platforms (comma-separated)", "e.g. PC, PlayStation"),
    ("gaming_focus", "Gaming preference: story (0) to competitive (1)", "0.0 to 1.0"),
    ("multiplayer_games", "Multiplayer games (comma-separated)", "e.g. Minecraft, Valorant"),
    ("active_hours", "Usual active hours, 0-23 (comma-separated)", "e.g. 8, 9, 20, 21"),
    ("board_games", "Board games (comma-separated)", "e.g. Chess, Catan"),
    ("board_complexity", "Preferred board-game complexity (1-5)", "1 casual to 5 heavy strategy"),
]

DEFAULT_PROFILE = {
    "music_artists": [], "albums": [], "album_depth": 0.5,
    "movie_genres": [], "movie_directors": [], "movie_studios": [],
    "ott_platforms": [], "weekly_watch_hours": 0.0,
    "tv_genres": [], "tv_universes": [], "tv_pace": "either",
    "hobbies": [], "sports_played": [], "sports_followed": [],
    "gaming_hardware": [], "gaming_focus": 0.5,
    "multiplayer_games": [], "active_hours": [],
    "board_games": [], "board_complexity": 3.0
}

# Symmetric hobby affinity examples. Add domain-specific pairs as desired.
HOBBY_AFFINITY = {
    ("cooking", "baking"): 0.85,
    ("photography", "travel"): 0.85,
    ("reading", "writing"): 0.80,
    ("tennis", "badminton"): 0.75,
    ("football", "f1"): 0.55,
    ("painting", "photography"): 0.65,
    ("gaming", "coding"): 0.60,
    ("music", "concerts"): 0.90,
}

# A small editable rarity-frequency catalogue. Unknown items receive neutral IDF.
RARITY_DF = {
    "taylor swift": 800, "the weeknd": 700, "drake": 750,
    "billie eilish": 600, "radiohead": 180, "mitski": 120,
    "arctic monkeys": 350, "conan gray": 170, "frank ocean": 140,
}
REFERENCE_POPULATION = 1000


def clean_list(value):
    """Convert a comma-separated string or iterable into normalized strings."""
    if value is None:
        return []
    if isinstance(value, str):
        values = value.split(",")
    else:
        values = list(value)
    result = []
    seen = set()
    for item in values:
        item = str(item).strip()
        if item:
            key = item.casefold()
            if key not in seen:
                result.append(item)
                seen.add(key)
    return result


def normalized_set(values):
    return {str(x).strip().casefold() for x in values if str(x).strip()}


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, float(value)))


def safe_number(value, default=0.0, low=None, high=None):
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = float(default)
    if low is not None:
        number = max(low, number)
    if high is not None:
        number = min(high, number)
    return number


def jaccard_similarity(a, b):
    a, b = normalized_set(a), normalized_set(b)
    if not a and not b:
        return None
    union = a | b
    return len(a & b) / len(union) if union else None


def cosine_similarity(a, b):
    keys = set(a) | set(b)
    if not keys:
        return None
    dot = sum(float(a.get(k, 0)) * float(b.get(k, 0)) for k in keys)
    norm_a = math.sqrt(sum(float(v) ** 2 for v in a.values()))
    norm_b = math.sqrt(sum(float(v) ** 2 for v in b.values()))
    if norm_a == 0 or norm_b == 0:
        return None
    return clamp(dot / (norm_a * norm_b))


def rarity_idf(item, frequency=None):
    frequency = frequency or RARITY_DF
    df = frequency.get(str(item).casefold(), None)
    if df is None:
        return 1.0
    return math.log(1 + REFERENCE_POPULATION / max(1, df))


def weighted_set_cosine(a, b, rarity=False):
    a, b = normalized_set(a), normalized_set(b)
    if not a and not b:
        return None
    if not a or not b:
        return 0.0

    def weight(item):
        return rarity_idf(item) if rarity else 1.0

    common = a & b
    numerator = sum(weight(x) ** 2 for x in common)
    norm_a = math.sqrt(sum(weight(x) ** 2 for x in a))
    norm_b = math.sqrt(sum(weight(x) ** 2 for x in b))
    if norm_a == 0 or norm_b == 0:
        return None
    return clamp(numerator / (norm_a * norm_b))


def compare_optional_list(a, b):
    """Jaccard where both empty is unavailable rather than an artificial perfect match."""
    return jaccard_similarity(a, b)


def profile_completeness(profile):
    """Fraction of the 10 domains with enough information to compare."""
    checks = [
        bool(profile.get("music_artists")),
        bool(profile.get("albums")),
        bool(profile.get("movie_genres") or profile.get("movie_directors") or profile.get("movie_studios")),
        bool(profile.get("ott_platforms")),
        bool(profile.get("tv_genres") or profile.get("tv_universes")),
        bool(profile.get("hobbies")),
        bool(profile.get("sports_played") or profile.get("sports_followed")),
        bool(profile.get("gaming_hardware")),
        bool(profile.get("multiplayer_games") and profile.get("active_hours")),
        bool(profile.get("board_games")),
    ]
    return sum(bool(x) for x in checks) / len(checks)


def _weighted_feature_cosine(a_features, b_features):
    """IDF-weighted cosine for movie genre/director/studio features."""
    keys = set(a_features) | set(b_features)
    if not keys:
        return None

    def idf(feature):
        # Use the final feature label as the rarity lookup key.
        item = feature.split(":", 1)[-1]
        return rarity_idf(item)

    dot = sum(a_features.get(k, 0) * b_features.get(k, 0) * idf(k) ** 2 for k in keys)
    norm_a = math.sqrt(sum(v ** 2 * idf(k) ** 2 for k, v in a_features.items()))
    norm_b = math.sqrt(sum(v ** 2 * idf(k) ** 2 for k, v in b_features.items()))
    if norm_a == 0 or norm_b == 0:
        return None
    return clamp(dot / (norm_a * norm_b))


def category_scores(a, b):
    """Return 10 category scores in 0..1, plus None for categories with insufficient data."""
    scores = {}

    # 1. Music artists: IDF-weighted cosine.
    scores["Music Artists"] = weighted_set_cosine(
        a.get("music_artists", []), b.get("music_artists", []), rarity=True
    )

    # 2. Album depth: 70% album-title Jaccard + 30% listening-depth similarity.
    album_overlap = compare_optional_list(a.get("albums", []), b.get("albums", []))
    if album_overlap is not None:
        depth_match = 1 - abs(
            clamp(a.get("album_depth", 0.5)) - clamp(b.get("album_depth", 0.5))
        )
        scores["Album Depth"] = clamp(0.7 * album_overlap + 0.3 * depth_match)
    else:
        scores["Album Depth"] = None

    # 3. Movie taste: combine genres, directors and studios into an IDF-style vector.
    # Each feature is prefixed so identical words in different fields do not collide.
    movie_a, movie_b = {}, {}
    for field in ("movie_genres", "movie_directors", "movie_studios"):
        for item in normalized_set(a.get(field, [])):
            movie_a[field + ":" + item] = 1.0
        for item in normalized_set(b.get(field, [])):
            movie_b[field + ":" + item] = 1.0
    scores["Movie Taste"] = _weighted_feature_cosine(movie_a, movie_b)

    # 4. OTT: platform overlap + Gaussian weekly-hours similarity (sigma=5).
    platforms_a = normalized_set(a.get("ott_platforms", []))
    platforms_b = normalized_set(b.get("ott_platforms", []))
    if platforms_a or platforms_b:
        if not platforms_a or not platforms_b:
            platform_match = 0.0
        else:
            platform_match = len(platforms_a & platforms_b) / min(len(platforms_a), len(platforms_b))
        hours_a = safe_number(a.get("weekly_watch_hours"), 0, 0, 168)
        hours_b = safe_number(b.get("weekly_watch_hours"), 0, 0, 168)
        gaussian = math.exp(-((hours_a - hours_b) ** 2) / (2 * 5.0 ** 2))
        scores["OTT Shows"] = clamp(0.5 * platform_match + 0.5 * gaussian)
    else:
        scores["OTT Shows"] = None

    # 5. TV series: 80% genre/universe vector cosine + 20% release-pace match.
    tv_a, tv_b = {}, {}
    for field in ("tv_genres", "tv_universes"):
        for item in normalized_set(a.get(field, [])):
            tv_a[field + ":" + item] = 1.0
        for item in normalized_set(b.get(field, [])):
            tv_b[field + ":" + item] = 1.0
    genre_score = cosine_similarity(tv_a, tv_b)
    if genre_score is not None:
        pace_a = str(a.get("tv_pace", "either")).casefold()
        pace_b = str(b.get("tv_pace", "either")).casefold()
        pace_match = 1.0 if pace_a == pace_b or "either" in (pace_a, pace_b) else 0.0
        scores["TV Series"] = clamp(0.8 * genre_score + 0.2 * pace_match)
    else:
        scores["TV Series"] = None

    # 6. Hobbies: average pairwise cross-affinity.
    hobbies_a = normalized_set(a.get("hobbies", []))
    hobbies_b = normalized_set(b.get("hobbies", []))
    if hobbies_a and hobbies_b:
        values = []
        for x in hobbies_a:
            for y in hobbies_b:
                if x == y:
                    values.append(1.0)
                else:
                    values.append(HOBBY_AFFINITY.get((x, y), HOBBY_AFFINITY.get((y, x), 0.0)))
        scores["Hobbies"] = clamp(sum(values) / len(values))
    else:
        scores["Hobbies"] = None

    # 7. Sports: 50% played + 50% followed; rivalry penalty can be configured.
    played = compare_optional_list(a.get("sports_played", []), b.get("sports_played", []))
    followed = compare_optional_list(a.get("sports_followed", []), b.get("sports_followed", []))
    if played is not None or followed is not None:
        components = []
        if played is not None:
            components.append((0.5, played))
        if followed is not None:
            components.append((0.5, followed))
        total_weight = sum(w for w, _ in components)
        sports_score = sum(w * s for w, s in components) / total_weight
        # Optional rivalry penalty is only applied to explicitly opposing team labels.
        rivalry = bool(a.get("rival_teams") and b.get("rival_teams") and
                       normalized_set(a["rival_teams"]) & normalized_set(b["rival_teams"]))
        scores["Sports"] = clamp(sports_score - (0.15 if rivalry else 0.0))
    else:
        scores["Sports"] = None

    # 8. Gaming: 40% hardware overlap + 60% gaming-focus similarity.
    hardware_a = normalized_set(a.get("gaming_hardware", []))
    hardware_b = normalized_set(b.get("gaming_hardware", []))
    if hardware_a or hardware_b:
        hardware_match = 1.0 if hardware_a & hardware_b else 0.0
        focus_match = 1 - abs(
            clamp(a.get("gaming_focus", 0.5)) - clamp(b.get("gaming_focus", 0.5))
        )
        scores["Gaming Ecosystem"] = clamp(0.4 * hardware_match + 0.6 * focus_match)
    else:
        scores["Gaming Ecosystem"] = None

    # 9. Multiplayer: game-title Jaccard multiplied by 24-hour activity cosine.
    games = compare_optional_list(a.get("multiplayer_games", []), b.get("multiplayer_games", []))
    hours_a = a.get("active_hours", [])
    hours_b = b.get("active_hours", [])
    if games is not None:
        if hours_a and hours_b:
            vec_a = {str(i): (1.0 if i in [int(x) for x in hours_a] else 0.0) for i in range(24)}
            vec_b = {str(i): (1.0 if i in [int(x) for x in hours_b] else 0.0) for i in range(24)}
            schedule_match = cosine_similarity(vec_a, vec_b)
        else:
            schedule_match = None
        scores["Multiplayer"] = clamp(games * schedule_match) if schedule_match is not None else games
    else:
        scores["Multiplayer"] = None

    # 10. Board games: BGG complexity-weight distance from the supplied specification.
    if a.get("board_games") and b.get("board_games"):
        complexity_match = 1 - abs(
            safe_number(a.get("board_complexity"), 3, 1, 5) -
            safe_number(b.get("board_complexity"), 3, 1, 5)
        ) / 4.0
        scores["Board Games"] = clamp(complexity_match)
    else:
        scores["Board Games"] = None

    return scores


def normalized_weights(weights):
    cleaned = {cat: safe_number(weights.get(cat, 3), 3, 1, 5) for cat in CATEGORIES}
    total = sum(cleaned.values())
    return {cat: value / total for cat, value in cleaned.items()}


def calculate_compatibility(profile_a, profile_b, weights_a=None, weights_b=None):
    """Use the average of both users' normalized weights (mutual weighting)."""
    weights_a = weights_a or {cat: 3 for cat in CATEGORIES}
    weights_b = weights_b or {cat: 3 for cat in CATEGORIES}
    wa, wb = normalized_weights(weights_a), normalized_weights(weights_b)
    mutual = {cat: (wa[cat] + wb[cat]) / 2 for cat in CATEGORIES}

    scores = category_scores(profile_a, profile_b)
    available = {cat: score for cat, score in scores.items() if score is not None}

    if not available:
        overall = None
    else:
        active_total = sum(mutual[cat] for cat in available)
        overall = 100 * sum(mutual[cat] * score for cat, score in available.items()) / active_total

    data_coverage = len(available) / len(CATEGORIES)
    profile_data = (profile_completeness(profile_a) + profile_completeness(profile_b)) / 2
    confidence = 100 * data_coverage * profile_data

    return {
        "overall": round(overall, 2) if overall is not None else None,
        "scores": scores,
        "weights": mutual,
        "confidence": round(confidence, 1),
        "available_categories": len(available),
        "shared": shared_interests(profile_a, profile_b),
        "differences": differing_interests(profile_a, profile_b),
    }


def interpret_score(score):
    if score is None:
        return "Not enough information"
    if score >= 90:
        return "Very high interest similarity"
    if score >= 80:
        return "High interest similarity"
    if score >= 70:
        return "Strong interest similarity"
    if score >= 60:
        return "Good interest similarity"
    if score >= 50:
        return "Moderate interest similarity"
    if score >= 35:
        return "Some shared interests"
    return "Limited measured overlap"


def shared_interests(a, b):
    fields = [
        ("Music artists", "music_artists"), ("Albums", "albums"),
        ("Movie genres", "movie_genres"), ("Movie directors", "movie_directors"),
        ("OTT platforms", "ott_platforms"), ("TV genres", "tv_genres"),
        ("TV universes", "tv_universes"), ("Hobbies", "hobbies"),
        ("Sports played", "sports_played"), ("Sports followed", "sports_followed"),
        ("Gaming platforms", "gaming_hardware"), ("Multiplayer games", "multiplayer_games"),
        ("Board games", "board_games")
    ]
    result = {}
    for label, field in fields:
        common = sorted(normalized_set(a.get(field, [])) & normalized_set(b.get(field, [])))
        if common:
            result[label] = common
    return result


def differing_interests(a, b):
    fields = [
        ("Music artists", "music_artists"), ("Movie genres", "movie_genres"),
        ("Hobbies", "hobbies"), ("Sports", "sports_played"),
        ("Gaming platforms", "gaming_hardware"), ("Board games", "board_games")
    ]
    result = {}
    for label, field in fields:
        only_a = sorted(normalized_set(a.get(field, [])) - normalized_set(b.get(field, [])))
        only_b = sorted(normalized_set(b.get(field, [])) - normalized_set(a.get(field, [])))
        if only_a or only_b:
            result[label] = {"first_profile": only_a, "second_profile": only_b}
    return result


def recommendations(a, b):
    """Suggest low-risk things to explore based on one-sided interests and affinity pairs."""
    suggestions = []
    for label, details in differing_interests(a, b).items():
        first = details["first_profile"]
        second = details["second_profile"]
        if first and second:
            suggestions.append(
                f"Take turns introducing one {label.lower()} interest: "
                f"{first[0]} and {second[0]}."
            )
        elif first:
            suggestions.append(f"One person could introduce {first[0]} ({label.lower()}).")
        elif second:
            suggestions.append(f"The other person could introduce {second[0]} ({label.lower()}).")

    hobby_a = normalized_set(a.get("hobbies", []))
    hobby_b = normalized_set(b.get("hobbies", []))
    for x in hobby_a:
        for y in hobby_b:
            affinity = HOBBY_AFFINITY.get((x, y), HOBBY_AFFINITY.get((y, x), 0))
            if affinity >= 0.75 and x != y:
                suggestions.append(f"Try a crossover activity combining {x} and {y}.")
    if not suggestions:
        suggestions.append("Ask each other about one interest that is important but not listed in the profiles.")
    return list(dict.fromkeys(suggestions))[:8]


def make_report(name_a, name_b, result):
    lines = [
        "=" * 68,
        "MULTI-DIMENSIONAL COMPATIBILITY REPORT",
        "=" * 68,
        f"Profiles: {name_a}  ×  {name_b}",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "IMPORTANT: This report measures overlap in entered interests only.",
        "It is not a measure of personal worth, friendship, or relationship quality.",
        "",
        f"OVERALL SCORE: {result['overall'] if result['overall'] is not None else 'N/A'}%",
        f"INTERPRETATION: {interpret_score(result['overall'])}",
        f"DATA CONFIDENCE: {result['confidence']}%",
        f"CATEGORIES WITH COMPARABLE DATA: {result['available_categories']}/10",
        "",
        "CATEGORY BREAKDOWN",
        "-" * 68,
    ]
    for cat in CATEGORIES:
        score = result["scores"].get(cat)
        value = "Not enough data" if score is None else f"{score * 100:.1f}%"
        lines.append(f"{cat:<24} {value}")
    lines += ["", "SHARED INTERESTS", "-" * 68]
    if result["shared"]:
        for label, items in result["shared"].items():
            lines.append(f"{label}: {', '.join(items)}")
    else:
        lines.append("No exact shared interests found in the entered data.")
    lines += ["", "DIFFERENCES / DISCOVERY OPPORTUNITIES", "-" * 68]
    if result["differences"]:
        for label, info in result["differences"].items():
            lines.append(f"{label}:")
            lines.append(f"  First profile only: {', '.join(info['first_profile']) or '—'}")
            lines.append(f"  Second profile only: {', '.join(info['second_profile']) or '—'}")
    else:
        lines.append("No listed differences found.")
    lines += ["", "SUGGESTED DISCOVERIES", "-" * 68]
    lines.extend("- " + x for x in recommendations_from_result(result))
    lines += ["", "=" * 68]
    return "\n".join(lines)


def recommendations_from_result(result):
    # Reconstruct neutral prompts from shared/different data without storing raw profiles.
    suggestions = []
    for label, info in result["differences"].items():
        left, right = info["first_profile"], info["second_profile"]
        if left and right:
            suggestions.append(f"Exchange recommendations: {left[0]} and {right[0]} ({label.lower()}).")
        elif left:
            suggestions.append(f"Introduce {left[0]} to the other person ({label.lower()}).")
        elif right:
            suggestions.append(f"Explore {right[0]} together ({label.lower()}).")
    return suggestions[:8] or ["Discuss an interest that neither profile captured."]


# --------------------------- DATABASE ---------------------------

class Database:
    def __init__(self, path=DB_FILE):
        self.connection = sqlite3.connect(str(path))
        self.connection.row_factory = sqlite3.Row
        self.create_tables()

    def create_tables(self):
        cur = self.connection.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                profile_json TEXT NOT NULL,
                weights_json TEXT NOT NULL,
                emotional_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_a_id INTEGER,
                user_b_id INTEGER,
                score REAL,
                confidence REAL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        self.connection.commit()

    def save_user(self, name, profile, weights, user_id=None, emotional=None):
        name = name.strip()
        if not name:
            raise ValueError("Profile name cannot be blank.")
        emotional = emotional or {}
        now = datetime.now().isoformat(timespec="seconds")
        cur = self.connection.cursor()
        if user_id:
            cur.execute("""
                UPDATE users SET name=?, profile_json=?, weights_json=?, emotional_json=?, updated_at=?
                WHERE id=?
            """, (name, json.dumps(profile), json.dumps(weights), json.dumps(emotional), now, user_id))
        else:
            cur.execute("""
                INSERT INTO users (name, profile_json, weights_json, emotional_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, json.dumps(profile), json.dumps(weights), json.dumps(emotional), now, now))
        self.connection.commit()
        return user_id or cur.lastrowid

    def get_users(self):
        rows = self.connection.execute("SELECT * FROM users ORDER BY name").fetchall()
        return [self._row_to_user(row) for row in rows]

    def get_user(self, user_id):
        row = self.connection.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return self._row_to_user(row) if row else None

    def find_user_by_name(self, name):
        row = self.connection.execute("SELECT * FROM users WHERE name=?", (name,)).fetchone()
        return self._row_to_user(row) if row else None

    def delete_user(self, user_id):
        self.connection.execute("DELETE FROM users WHERE id=?", (user_id,))
        self.connection.commit()

    def save_comparison(self, id_a, id_b, result):
        self.connection.execute("""
            INSERT INTO comparisons
            (user_a_id, user_b_id, score, confidence, result_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            id_a, id_b, result["overall"], result["confidence"],
            json.dumps(result), datetime.now().isoformat(timespec="seconds")
        ))
        self.connection.commit()

    def history(self):
        return self.connection.execute("""
            SELECT c.*, a.name AS name_a, b.name AS name_b
            FROM comparisons c
            LEFT JOIN users a ON a.id=c.user_a_id
            LEFT JOIN users b ON b.id=c.user_b_id
            ORDER BY c.id DESC LIMIT 100
        """).fetchall()

    @staticmethod
    def _row_to_user(row):
        if row is None:
            return None
        return {
            "id": row["id"], "name": row["name"],
            "profile": json.loads(row["profile_json"]),
            "weights": json.loads(row["weights_json"]),
            "emotional": json.loads(row["emotional_json"]),
            "created_at": row["created_at"], "updated_at": row["updated_at"]
        }

    def close(self):
        self.connection.close()


# --------------------------- INPUT / PROFILE ---------------------------

def default_weights():
    return {cat: 3 for cat in CATEGORIES}


def ask_profile(name=""):
    print("\nEnter profile details. Leave a field blank to keep its default.")
    profile = dict(DEFAULT_PROFILE)
    for key, question, hint in PROFILE_FIELDS:
        raw = input(f"{question}\n  {hint}\n> ").strip()
        if not raw:
            continue
        if key in (
            "music_artists", "albums", "movie_genres", "movie_directors",
            "movie_studios", "ott_platforms", "tv_genres", "tv_universes",
            "hobbies", "sports_played", "sports_followed", "gaming_hardware",
            "multiplayer_games", "board_games", "active_hours"
        ):
            values = clean_list(raw)
            if key == "active_hours":
                profile[key] = [int(safe_number(x, 0, 0, 23)) for x in values]
            else:
                profile[key] = values
        elif key in ("album_depth", "gaming_focus"):
            profile[key] = safe_number(raw, profile[key], 0, 1)
        elif key == "weekly_watch_hours":
            profile[key] = safe_number(raw, profile[key], 0, 168)
        elif key == "board_complexity":
            profile[key] = safe_number(raw, profile[key], 1, 5)
        elif key == "tv_pace":
            choice = raw.casefold()
            profile[key] = choice if choice in ("binge", "weekly", "either") else "either"
    return profile


def ask_weights():
    print("\nSet how important each category is to you (1=low, 5=high).")
    weights = {}
    for cat in CATEGORIES:
        weights[cat] = int(safe_number(input(f"{cat} [1-5, default 3]: ") or 3, 3, 1, 5))
    return weights


# --------------------------- CONSOLE APP ---------------------------

def print_users(users):
    if not users:
        print("No saved profiles yet.")
        return
    print("\nSAVED PROFILES")
    for user in users:
        print(f"  [{user['id']}] {user['name']}  | profile data: {profile_completeness(user['profile'])*100:.0f}%")


def show_result(name_a, name_b, result):
    print("\n" + "=" * 64)
    print(f"COMPATIBILITY: {name_a} × {name_b}")
    print("=" * 64)
    print("Overall:", "N/A" if result["overall"] is None else f"{result['overall']}%")
    print("Interpretation:", interpret_score(result["overall"]))
    print(f"Data confidence: {result['confidence']}% ({result['available_categories']}/10 categories)")
    print("\nCATEGORY SCORES")
    for cat in CATEGORIES:
        score = result["scores"][cat]
        print(f"  {cat:<22}: {'Not enough data' if score is None else f'{score*100:5.1f}%'}")
    print("\nSHARED INTERESTS")
    if not result["shared"]:
        print("  No exact shared interests in the entered data.")
    for label, items in result["shared"].items():
        print(f"  {label}: {', '.join(items)}")
    print("\nDISCOVERY IDEAS")
    for item in recommendations_from_result(result):
        print("  -", item)
    print("=" * 64)


def console_app(db):
    while True:
        print("\n" + "=" * 58)
        print(APP_NAME)
        print("=" * 58)
        print("1. Create profile")
        print("2. View profiles")
        print("3. Edit profile")
        print("4. Compare two profiles")
        print("5. Rank compatibility against a profile")
        print("6. Compatibility challenge")
        print("7. Comparison history")
        print("8. Export profiles (JSON/CSV)")
        print("9. Delete profile")
        print("0. Exit")
        choice = input("\nChoose: ").strip()

        if choice == "1":
            name = input("Profile name: ").strip()
            if db.find_user_by_name(name):
                print("That profile name already exists.")
                continue
            profile = ask_profile(name)
            weights = ask_weights()
            try:
                uid = db.save_user(name, profile, weights)
                print(f"Profile saved with ID {uid}.")
            except sqlite3.IntegrityError:
                print("A profile with that name already exists.")

        elif choice == "2":
            print_users(db.get_users())

        elif choice == "3":
            print_users(db.get_users())
            uid = input("Enter profile ID to edit: ").strip()
            user = db.get_user(int(uid)) if uid.isdigit() else None
            if not user:
                print("Profile not found.")
                continue
            print("Re-enter fields; blank answers use defaults. This replaces the profile.")
            profile = ask_profile(user["name"])
            weights = ask_weights()
            db.save_user(user["name"], profile, weights, user["id"])
            print("Profile updated.")

        elif choice == "4":
            users = db.get_users()
            print_users(users)
            try:
                a_id = int(input("First profile ID: "))
                b_id = int(input("Second profile ID: "))
                a, b = db.get_user(a_id), db.get_user(b_id)
                if not a or not b or a_id == b_id:
                    print("Choose two different existing profiles.")
                    continue
                result = calculate_compatibility(a["profile"], b["profile"], a["weights"], b["weights"])
                show_result(a["name"], b["name"], result)
                db.save_comparison(a_id, b_id, result)
                if input("Save a text report? (y/n): ").lower() == "y":
                    EXPORT_DIR.mkdir(exist_ok=True)
                    path = EXPORT_DIR / f"report_{a_id}_{b_id}_{datetime.now():%Y%m%d_%H%M%S}.txt"
                    path.write_text(make_report(a["name"], b["name"], result), encoding="utf-8")
                    print("Saved:", path)
            except ValueError:
                print("Please enter valid numeric IDs.")

        elif choice == "5":
            users = db.get_users()
            print_users(users)
            try:
                uid = int(input("Choose the profile to compare against: "))
                base = db.get_user(uid)
                if not base:
                    print("Profile not found.")
                    continue
                ranking = []
                for other in users:
                    if other["id"] != uid:
                        result = calculate_compatibility(base["profile"], other["profile"], base["weights"], other["weights"])
                        if result["overall"] is not None:
                            ranking.append((result["overall"], other["name"], result["confidence"]))
                ranking.sort(reverse=True)
                print(f"\nCompatibility ranking for {base['name']}:")
                for position, (score, name, confidence) in enumerate(ranking, 1):
                    print(f"{position:>2}. {name:<24} {score:5.1f}%  | data confidence {confidence:.1f}%")
            except ValueError:
                print("Please enter a valid ID.")

        elif choice == "6":
            print("Enter a quick set of interests for a two-person challenge.")
            p1 = dict(DEFAULT_PROFILE)
            p2 = dict(DEFAULT_PROFILE)
            for label, profile in (("Person A", p1), ("Person B", p2)):
                print("\n" + label)
                profile["music_artists"] = clean_list(input("Artists: "))
                profile["movie_genres"] = clean_list(input("Movie genres: "))
                profile["hobbies"] = clean_list(input("Hobbies: "))
                profile["sports_played"] = clean_list(input("Sports played: "))
                profile["multiplayer_games"] = clean_list(input("Multiplayer games: "))
            result = calculate_compatibility(p1, p2)
            show_result("Person A", "Person B", result)

        elif choice == "7":
            rows = db.history()
            if not rows:
                print("No comparison history yet.")
            for row in rows:
                score = "N/A" if row["score"] is None else f"{row['score']:.1f}%"
                print(f"#{row['id']} | {row['name_a']} × {row['name_b']} | {score} | {row['created_at']}")

        elif choice == "8":
            EXPORT_DIR.mkdir(exist_ok=True)
            users = db.get_users()
            json_path = EXPORT_DIR / "profiles_export.json"
            json_path.write_text(json.dumps(users, indent=2), encoding="utf-8")
            csv_path = EXPORT_DIR / "profiles_export.csv"
            with csv_path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=["id", "name", "profile", "weights", "created_at", "updated_at"])
                writer.writeheader()
                for user in users:
                    row = dict(user)
                    row["profile"] = json.dumps(row["profile"], ensure_ascii=False)
                    row["weights"] = json.dumps(row["weights"], ensure_ascii=False)
                    writer.writerow(row)
            print("Exported:", json_path, "and", csv_path)

        elif choice == "9":
            print_users(db.get_users())
            uid = input("Profile ID to delete: ").strip()
            if uid.isdigit() and db.get_user(int(uid)):
                confirm = input("Type DELETE to confirm: ")
                if confirm == "DELETE":
                    db.delete_user(int(uid))
                    print("Profile deleted.")
            else:
                print("Profile not found.")

        elif choice == "0":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Try again.")


# --------------------------- TKINTER GUI ---------------------------

def launch_gui(db):
    try:
        import tkinter as tk
        from tkinter import ttk, messagebox, simpledialog, filedialog
    except ImportError:
        print("Tkinter is not available. Starting console mode.")
        console_app(db)
        return

    root = tk.Tk()
    root.title(APP_NAME)
    root.geometry("1050x720")
    root.minsize(850, 600)

    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    outer = ttk.Frame(root, padding=16)
    outer.pack(fill="both", expand=True)
    header = ttk.Label(outer, text=APP_NAME, font=("Segoe UI", 20, "bold"))
    header.pack(anchor="w")
    ttk.Label(
        outer,
        text="Compare entertainment and hobby interests. Scores reflect entered data, not personal worth.",
        wraplength=950
    ).pack(anchor="w", pady=(4, 12))

    body = ttk.Frame(outer)
    body.pack(fill="both", expand=True)
    left = ttk.Frame(body, width=260)
    left.pack(side="left", fill="y", padx=(0, 14))
    right = ttk.Frame(body)
    right.pack(side="left", fill="both", expand=True)

    ttk.Label(left, text="SAVED PROFILES", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    listbox = tk.Listbox(left, height=20, exportselection=False)
    listbox.pack(fill="both", expand=True, pady=6)

    def refresh_users():
        listbox.delete(0, tk.END)
        for user in db.get_users():
            listbox.insert(tk.END, f"{user['id']} | {user['name']}")

    output = tk.Text(right, wrap="word", font=("Consolas", 10), height=28)
    output.pack(fill="both", expand=True)

    def show_text(text):
        output.delete("1.0", tk.END)
        output.insert(tk.END, text)

    def selected_user():
        selection = listbox.curselection()
        if not selection:
            messagebox.showinfo("Select profile", "Select a profile from the list.")
            return None
        line = listbox.get(selection[0])
        user_id = int(line.split("|", 1)[0].strip())
        return db.get_user(user_id)

    def create_gui_profile():
        name = simpledialog.askstring("New profile", "Profile name:")
        if not name:
            return
        if db.find_user_by_name(name):
            messagebox.showerror("Duplicate", "A profile with that name already exists.")
            return
        profile = dict(DEFAULT_PROFILE)
        for key, question, hint in PROFILE_FIELDS:
            raw = simpledialog.askstring("Profile questionnaire", question + "\n" + hint)
            if raw is None or not raw.strip():
                continue
            if key in (
                "music_artists", "albums", "movie_genres", "movie_directors",
                "movie_studios", "ott_platforms", "tv_genres", "tv_universes",
                "hobbies", "sports_played", "sports_followed", "gaming_hardware",
                "multiplayer_games", "board_games", "active_hours"
            ):
                values = clean_list(raw)
                profile[key] = [int(safe_number(x, 0, 0, 23)) for x in values] if key == "active_hours" else values
            elif key in ("album_depth", "gaming_focus"):
                profile[key] = safe_number(raw, profile[key], 0, 1)
            elif key == "weekly_watch_hours":
                profile[key] = safe_number(raw, profile[key], 0, 168)
            elif key == "board_complexity":
                profile[key] = safe_number(raw, profile[key], 1, 5)
            elif key == "tv_pace":
                profile[key] = raw.casefold() if raw.casefold() in ("binge", "weekly", "either") else "either"
        weights = default_weights()
        db.save_user(name, profile, weights)
        refresh_users()
        messagebox.showinfo("Saved", f"Profile '{name}' created.")

    def edit_gui_profile():
        user = selected_user()
        if not user:
            return
        profile = dict(user["profile"])
        for key, question, hint in PROFILE_FIELDS:
            current = profile.get(key, "")
            shown = ", ".join(map(str, current)) if isinstance(current, list) else str(current)
            raw = simpledialog.askstring("Edit profile", question + "\n" + hint, initialvalue=shown)
            if raw is None:
                continue
            if key in (
                "music_artists", "albums", "movie_genres", "movie_directors",
                "movie_studios", "ott_platforms", "tv_genres", "tv_universes",
                "hobbies", "sports_played", "sports_followed", "gaming_hardware",
                "multiplayer_games", "board_games", "active_hours"
            ):
                values = clean_list(raw)
                profile[key] = [int(safe_number(x, 0, 0, 23)) for x in values] if key == "active_hours" else values
            elif key in ("album_depth", "gaming_focus"):
                profile[key] = safe_number(raw, profile[key], 0, 1)
            elif key == "weekly_watch_hours":
                profile[key] = safe_number(raw, profile[key], 0, 168)
            elif key == "board_complexity":
                profile[key] = safe_number(raw, profile[key], 1, 5)
            elif key == "tv_pace":
                profile[key] = raw.casefold() if raw.casefold() in ("binge", "weekly", "either") else "either"
        db.save_user(user["name"], profile, user["weights"], user["id"])
        refresh_users()
        messagebox.showinfo("Updated", "Profile updated.")

    def compare_gui_profiles():
        users = db.get_users()
        if len(users) < 2:
            messagebox.showinfo("Need profiles", "Create at least two profiles first.")
            return
        names = [u["name"] for u in users]
        first = simpledialog.askstring("Compare", "First profile name:\n" + ", ".join(names))
        second = simpledialog.askstring("Compare", "Second profile name:\n" + ", ".join(names))
        a, b = db.find_user_by_name(first or ""), db.find_user_by_name(second or "")
        if not a or not b or a["id"] == b["id"]:
            messagebox.showerror("Invalid selection", "Enter two different saved profile names.")
            return
        result = calculate_compatibility(a["profile"], b["profile"], a["weights"], b["weights"])
        show_text(make_report(a["name"], b["name"], result))
        db.save_comparison(a["id"], b["id"], result)

    def rank_gui():
        base = selected_user()
        if not base:
            return
        ranking = []
        for other in db.get_users():
            if other["id"] != base["id"]:
                result = calculate_compatibility(base["profile"], other["profile"], base["weights"], other["weights"])
                if result["overall"] is not None:
                    ranking.append((result["overall"], other["name"], result["confidence"]))
        ranking.sort(reverse=True)
        lines = [f"COMPATIBILITY RANKING FOR {base['name']}", ""]
        if not ranking:
            lines.append("No other comparable profiles.")
        for i, (score, name, confidence) in enumerate(ranking, 1):
            lines.append(f"{i}. {name}: {score:.1f}% | data confidence {confidence:.1f}%")
        show_text("\n".join(lines))

    def history_gui():
        lines = ["COMPARISON HISTORY", ""]
        rows = db.history()
        if not rows:
            lines.append("No saved comparisons yet.")
        for row in rows:
            score = "N/A" if row["score"] is None else f"{row['score']:.1f}%"
            lines.append(f"{row['name_a']} × {row['name_b']} | {score} | {row['created_at']}")
        show_text("\n".join(lines))

    def export_gui():
        users = db.get_users()
        if not users:
            messagebox.showinfo("No profiles", "There are no profiles to export.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json"), ("CSV", "*.csv")]
        )
        if not path:
            return
        if path.lower().endswith(".csv"):
            with open(path, "w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=["id", "name", "profile", "weights"])
                writer.writeheader()
                for user in users:
                    writer.writerow({
                        "id": user["id"], "name": user["name"],
                        "profile": json.dumps(user["profile"]),
                        "weights": json.dumps(user["weights"])
                    })
        else:
            Path(path).write_text(json.dumps(users, indent=2), encoding="utf-8")
        messagebox.showinfo("Exported", f"Saved to:\n{path}")

    def delete_gui_profile():
        user = selected_user()
        if not user:
            return
        if messagebox.askyesno("Delete profile", f"Delete '{user['name']}'?"):
            db.delete_user(user["id"])
            refresh_users()
            show_text(f"Deleted profile: {user['name']}")

    buttons = [
        ("Create profile", create_gui_profile),
        ("Edit selected", edit_gui_profile),
        ("Compare profiles", compare_gui_profiles),
        ("Rank against selected", rank_gui),
        ("Comparison history", history_gui),
        ("Export profiles", export_gui),
        ("Delete selected", delete_gui_profile),
    ]
    button_frame = ttk.Frame(left)
    button_frame.pack(fill="x", pady=8)
    for label, command in buttons:
        ttk.Button(button_frame, text=label, command=command).pack(fill="x", pady=2)

    refresh_users()
    show_text(
        "Welcome!\n\n"
        "1. Create at least two profiles.\n"
        "2. Select a profile and choose an action.\n"
        "3. Compare profiles to see the category breakdown, shared interests,\n"
        "   differences and discovery suggestions.\n\n"
        "Tip: More complete profiles produce more meaningful comparisons.\n"
        "The confidence indicator reflects data coverage, not scientific certainty."
    )
    root.protocol("WM_DELETE_WINDOW", lambda: (db.close(), root.destroy()))
    root.mainloop()


# --------------------------- OPTIONAL RADAR CHART ---------------------------

def show_radar_chart(result, name_a="Profile A", name_b="Profile B"):
    """Optional chart helper; requires matplotlib. Category values are comparison scores."""
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("Radar charts require matplotlib and numpy.")
        print("Install with: py -m pip install matplotlib numpy")
        return

    values = [result["scores"][cat] or 0 for cat in CATEGORIES]
    angles = np.linspace(0, 2 * np.pi, len(CATEGORIES), endpoint=False).tolist()
    values += values[:1]
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={"polar": True})
    ax.plot(angles, values, linewidth=2, label="Compatibility")
    ax.fill(angles, values, alpha=0.18)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(CATEGORIES, fontsize=8)
    ax.set_ylim(0, 1)
    ax.set_title(f"Interest similarity: {name_a} × {name_b}")
    ax.grid(True)
    plt.tight_layout()
    plt.show()


def main():
    print("\n" + APP_NAME)
    print("Starting database:", DB_FILE)
    db = Database()
    try:
        try:
            choice = input("\nLaunch (G)raphical interface or (C)onsole? [G]: ").strip().lower()
        except EOFError:
            choice = "c"
        if choice in ("c", "console"):
            console_app(db)
            db.close()
        else:
            launch_gui(db)
    except KeyboardInterrupt:
        print("\nExiting.")
        try:
            db.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
