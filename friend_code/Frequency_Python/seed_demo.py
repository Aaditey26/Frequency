#!/usr/bin/env python
"""Seed demo users for Frequency with emotional profiles pre-filled."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import frequency_engine as engine

# The app uses frequency_data.db, not the engine's default compatibility_data.db
DB_PATH = Path(__file__).parent / "frequency_data.db"


DEMO_A = {
    "name": "Alex (demo)",
    "profile": {
        "user_id": "alex_demo",
        "name": "Alex",
        "music_artists": ["Radiohead", "Bon Iver", "Mitski", "Phoebe Bridgers"],
        "albums": ["In Rainbows", "For Emma, Forever Ago", "Puberty 2"],
        "album_depth": 0.85,
        "movie_genres": ["sci-fi", "psychological thriller", "indie"],
        "movie_directors": ["Christopher Nolan", "Denis Villeneuve", "Charlie Kaufman"],
        "movie_studios": ["A24"],
        "ott_platforms": ["Netflix", "Mubi"],
        "weekly_watch_hours": 7.0,
        "tv_genres": ["drama", "sci-fi", "comedy"],
        "tv_universes": ["Black Mirror", "Severance"],
        "tv_pace": "binge",
        "hobbies": ["photography", "creative writing", "gaming", "hiking"],
        "sports_played": ["rock climbing", "yoga"],
        "sports_followed": [],
        "rival_teams": [],
        "gaming_hardware": ["PC", "PS5"],
        "gaming_focus": 0.3,
        "multiplayer_games": ["Minecraft", "Destiny 2", "It Takes Two"],
        "active_hours": [20, 21, 22, 23],
        "board_games": ["Gloomhaven", "Wingspan", "Spirit Island"],
        "board_complexity": 4.0,
    },
    "weights": {
        "Music Artists": 5, "Album Depth": 4, "Movie Taste": 4,
        "OTT Shows": 3, "TV Series": 4, "Hobbies": 5,
        "Sports": 2, "Gaming Ecosystem": 4, "Multiplayer": 5, "Board Games": 4
    },
    "emotional": {
        "personality": {
            "openness": 8,
            "conscientiousness": 7,
            "extraversion": 5,
            "agreeableness": 8,
            "neuroticism": 3,
            "attachment_style": "secure",
            "conflict_style": "talk_it_out",
        },
        "social_energy": {
            "time_with_people_feels_good": 7,
            "alone_time_needed": 4,
            "meet_frequency": 6,
        },
        "easy_situations": [
            {"situation": "quiet_dinners", "rating": 9},
            {"situation": "deep_talks", "rating": 8},
            {"situation": "gaming_together", "rating": 9},
            {"situation": "outdoor_walks", "rating": 8},
            {"situation": "planned_dates", "rating": 8},
            {"situation": "morning_coffee", "rating": 7},
        ],
        "hard_situations": [
            {"situation": "loud_crowds", "rating": 6},
            {"situation": "surprise_plans", "rating": 5},
            {"situation": "being_ignored", "rating": 4},
            {"situation": "sudden_schedule_changes", "rating": 4},
        ],
        "what_helps": [
            {"action": "check_in_gently", "rating": 9},
            {"action": "give_me_space", "rating": 8},
            {"action": "plan_ahead", "rating": 7},
            {"action": "verbal_affirmation", "rating": 7},
        ],
    },
}

DEMO_B = {
    "name": "Sam (demo)",
    "profile": {
        "user_id": "sam_demo",
        "name": "Sam",
        "music_artists": ["Radiohead", "The National", "Big Thief", "Angel Olsen"],
        "albums": ["In Rainbows", "Boxer", "Capacity"],
        "album_depth": 0.8,
        "movie_genres": ["sci-fi", "drama", "indie"],
        "movie_directors": ["Christopher Nolan", "Denis Villeneuve", "Greta Gerwig"],
        "movie_studios": ["A24", "Neon"],
        "ott_platforms": ["Netflix", "Hulu", "Criterion"],
        "weekly_watch_hours": 8.0,
        "tv_genres": ["drama", "sci-fi", "comedy"],
        "tv_universes": ["Black Mirror", "The Bear"],
        "tv_pace": "weekly",
        "hobbies": ["photography", "reading", "board games", "cooking"],
        "sports_played": ["hiking", "tennis"],
        "sports_followed": ["F1"],
        "rival_teams": [],
        "gaming_hardware": ["PC", "Switch"],
        "gaming_focus": 0.4,
        "multiplayer_games": ["Minecraft", "Mario Kart", "Jackbox"],
        "active_hours": [19, 20, 21, 22],
        "board_games": ["Wingspan", "Azul", "Catan", "Gloomhaven"],
        "board_complexity": 3.5,
    },
    "weights": {
        "Music Artists": 4, "Album Depth": 4, "Movie Taste": 5,
        "OTT Shows": 3, "TV Series": 5, "Hobbies": 4,
        "Sports": 3, "Gaming Ecosystem": 3, "Multiplayer": 4, "Board Games": 5
    },
    "emotional": {
        "personality": {
            "openness": 7,
            "conscientiousness": 6,
            "extraversion": 5,
            "agreeableness": 6,
            "neuroticism": 5,
            "attachment_style": "secure",
            "conflict_style": "need_space_first",
        },
        "social_energy": {
            "time_with_people_feels_good": 5,
            "alone_time_needed": 7,
            "meet_frequency": 4,
        },
        "easy_situations": [
            {"situation": "quiet_dinners", "rating": 8},
            {"situation": "cooking_together", "rating": 9},
            {"situation": "gaming_together", "rating": 9},
            {"situation": "outdoor_walks", "rating": 7},
            {"situation": "planned_dates", "rating": 8},
            {"situation": "watching_movies", "rating": 7},
        ],
        "hard_situations": [
            {"situation": "being_criticized", "rating": 5},
            {"situation": "sudden_schedule_changes", "rating": 5},
            {"situation": "unexpected_visitors", "rating": 4},
        ],
        "what_helps": [
            {"action": "give_me_space", "rating": 9},
            {"action": "reassure_me", "rating": 8},
            {"action": "plan_ahead", "rating": 7},
            {"action": "listen_without_fixing", "rating": 7},
        ],
    },
}


def main():
    db = engine.Database(DB_PATH)

    # Check if demos already exist
    users = db.get_users()
    existing_names = {u["name"] for u in users}

    for demo in [DEMO_A, DEMO_B]:
        if demo["name"] in existing_names:
            print(f"Demo '{demo['name']}' already exists, skipping.")
            continue

        user_id = db.save_user(
            demo["name"],
            demo["profile"],
            demo["weights"],
            None,
            demo["emotional"]
        )
        print(f"Created demo user: {demo['name']} (id={user_id})")

    print("\nDone! Run the app and go to 'Chemistry' page to simulate.")
    print("Command: cd /home/aadi/frequency && python -m streamlit run friend_code/Frequency_Python/app.py")
    print("Then open: http://localhost:8501")


if __name__ == "__main__":
    main()