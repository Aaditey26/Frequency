"""Seed script to create demo users with realistic profiles."""
import argparse
import asyncio
import random
from datetime import date, datetime
from typing import List
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db, init_db
from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.emotional import EmotionalProfile
from freq_app.models.preference import Preference
from freq_app.services.auth import AuthService
from freq_app.services.profile import ProfileService
from freq_app.services.emotional import EmotionalProfileService
from freq_app.services.preference import PreferenceService
from freq_app.services.matching import MatchingService
from freq_app.schemas.profile import ProfileCreate, TasteDimension
from freq_app.schemas.emotional import EmotionalProfileCreate, BigFive
from freq_app.schemas.preference import PreferenceCreate, PreferenceUpdate
from freq_app.core.config import settings


# Sample data for generating realistic profiles
FIRST_NAMES = [
    "Alex", "Sam", "Jordan", "Taylor", "Casey", "Riley", "Avery", "Quinn",
    "Morgan", "Cameron", "Drew", "Peyton", "Reese", "Rowan", "Sage", "Skyler",
    "Jamie", "Kai", "River", "Phoenix", "Emerson", "Finley", "Hayden", "Jesse",
    "Kendall", "Lane", "Marley", "Nico", "Oakley", "Parker", "Quinn", "Reese",
    "Sawyer", "Tatum", "Unity", "Vaughn", "Wren", "Xander", "Yael", "Zion",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
]

CITIES = [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia",
    "San Antonio", "San Diego", "Dallas", "San Jose", "Austin", "Jacksonville",
    "Fort Worth", "Columbus", "Charlotte", "San Francisco", "Indianapolis", "Seattle",
    "Denver", "Washington", "Boston", "El Paso", "Nashville", "Detroit", "Oklahoma City",
    "Portland", "Las Vegas", "Memphis", "Louisville", "Baltimore", "Milwaukee",
]

GENDERS = ["man", "woman", "nonbinary"]

MUSIC_ITEMS = [
    "Indie Rock", "Hip Hop", "Electronic", "Jazz", "Classical", "Folk", "R&B",
    "Country", "Pop", "Metal", "Reggae", "Blues", "World", "Ambient", "Punk",
]

MOVIES_ITEMS = [
    "Sci-Fi", "Drama", "Comedy", "Thriller", "Action", "Horror", "Documentary",
    "Animation", "Romance", "Fantasy", "Mystery", "Crime", "Adventure", "Biography",
]

BOOKS_ITEMS = [
    "Science Fiction", "Fantasy", "Mystery", "Non-Fiction", "Literary Fiction",
    "Biography", "History", "Self-Help", "Philosophy", "Poetry", "Graphic Novels",
]

TV_ITEMS = [
    "Drama Series", "Comedy Series", "Sci-Fi/Fantasy", "Documentary", "Reality TV",
    "Crime/Thriller", "Animation", "Miniseries", "Talk Shows", "Game Shows",
]

PODCASTS_ITEMS = [
    "True Crime", "Technology", "Science", "History", "Comedy", "Business",
    "Health", "Politics", "Storytelling", "Interview", "Educational",
]

GAMES_ITEMS = [
    "RPG", "Strategy", "Action", "Puzzle", "Simulation", "Sports", "Indie",
    "MMO", "FPS", "Adventure", "Horror", "Fighting", "Racing",
]

FOOD_ITEMS = [
    "Italian", "Mexican", "Japanese", "Thai", "Indian", "Mediterranean", "Chinese",
    "Korean", "Vietnamese", "French", "Greek", "Ethiopian", "Peruvian", "Caribbean",
]

TRAVEL_ITEMS = [
    "Beach", "Mountains", "Cities", "Nature", "Adventure", "Cultural", "Relaxation",
    "Road Trips", "Camping", "Luxury", "Backpacking", "Food Tourism", "History",
]

HOBBIES_ITEMS = [
    "Reading", "Hiking", "Cooking", "Photography", "Gaming", "Music", "Art",
    "Writing", "Fitness", "Gardening", "DIY", "Languages", "Volunteering",
    "Dancing", "Yoga", "Cycling", "Swimming", "Travel", "Collecting",
]

VALUES_ITEMS = [
    "Honesty", "Kindness", "Ambition", "Creativity", "Family", "Freedom",
    "Growth", "Loyalty", "Open-mindedness", "Responsibility", "Spirituality",
    "Sustainability", "Adventure", "Stability", "Compassion", "Independence",
]


def random_date_of_birth(min_age=18, max_age=45):
    """Generate random date of birth."""
    today = date.today()
    start_year = today.year - max_age
    end_year = today.year - min_age
    year = random.randint(start_year, end_year)
    month = random.randint(1, 12)
    day = random.randint(1, 28)  # Safe for all months
    return date(year, month, day)


def random_taste_dimension(items_pool, num_items=None):
    """Generate a random taste dimension."""
    if num_items is None:
        num_items = random.randint(3, 8)
    selected = random.sample(items_pool, min(num_items, len(items_pool)))
    weights = {item: random.randint(1, 5) for item in selected}
    return {"items": selected, "weights": weights}


def random_big_five():
    """Generate random Big Five personality traits."""
    # Generate correlated traits (somewhat realistic)
    base = [random.random() for _ in range(5)]
    # Add some correlation structure
    return {
        "openness": round(random.random(), 2),
        "conscientiousness": round(random.random(), 2),
        "extraversion": round(random.random(), 2),
        "agreeableness": round(random.random(), 2),
        "neuroticism": round(random.random(), 2),
    }


def random_attachment():
    """Generate random attachment style."""
    # Ensure they sum to roughly 1
    vals = [random.random() for _ in range(4)]
    total = sum(vals)
    return {
        "secure": round(vals[0] / total, 2),
        "anxious": round(vals[1] / total, 2),
        "avoidant": round(vals[2] / total, 2),
        "disorganized": round(vals[3] / total, 2),
    }


def random_conflict_style():
    """Generate random conflict style."""
    vals = [random.random() for _ in range(5)]
    total = sum(vals)
    return {
        "pursue": round(vals[0] / total, 2),
        "withdraw": round(vals[1] / total, 2),
        "escalate": round(vals[2] / total, 2),
        "need_space_first": round(vals[3] / total, 2),
        "check_in_gently": round(vals[4] / total, 2),
    }


def random_social_energy():
    """Generate random social energy profile."""
    return {
        "recharges_alone": round(random.random(), 2),
        "recharges_with_others": round(random.random(), 2),
        "group_comfort": round(random.random(), 2),
        "one_on_one_preference": round(random.random(), 2),
    }


def random_easy_situations():
    """Generate random easy situations."""
    situations = [
        "Trying a new restaurant together",
        "Planning a weekend trip",
        "Cooking a meal together",
        "Watching a movie at home",
        "Going for a walk/hike",
        "Playing a board game",
        "Visiting a museum or gallery",
        "Having a deep conversation",
        "Supporting each other's goals",
        "Celebrating a small win",
    ]
    return random.sample(situations, random.randint(3, 6))


def random_hard_situations():
    """Generate random hard situations with trait ratings and what helps."""
    situations = [
        "Partner is stressed about work",
        "Disagreement about future plans",
        "One partner needs more alone time",
        "Financial stress",
        "Family conflict",
        "Health scare",
        "Feeling unappreciated",
        "Miscommunication about feelings",
        "Different social energy needs",
        "Trust issue from past",
    ]

    helps = [
        "Listen without trying to fix",
        "Give space then check in gently",
        "Talk it out calmly",
        "Physical affection",
        "Write down thoughts first",
        "Schedule a dedicated time to talk",
        "Remind each other of commitment",
        "Seek to understand before being understood",
        "Take a break and return later",
        "Express appreciation",
    ]

    selected = random.sample(situations, random.randint(3, 5))
    result = []
    for s in selected:
        result.append({
            "situation": s,
            "trait_rating": random.randint(2, 5),
            "what_helps": random.choice(helps),
        })
    return result


async def create_demo_user(session: AsyncSession, index: int) -> User:
    """Create a single demo user with all profiles."""
    auth_service = AuthService(session)
    profile_service = ProfileService(session)
    emotional_service = EmotionalProfileService(session)
    pref_service = PreferenceService(session)

    first_name = random.choice(FIRST_NAMES)
    last_name = random.choice(LAST_NAMES)
    display_name = f"{first_name}{last_name}{index}"
    age = random.randint(18, 45)
    city = random.choice(CITIES)
    gender = random.choice(GENDERS)

    # Create user using quick start (device secret auth)
    user, _, _ = await auth_service.create_user_quick_start(
        display_name=display_name,
        gender=gender,
        age=age,
        city=city,
        invite_code=settings.APP_INVITE_CODE,
    )
    user.is_verified = True  # Skip verification for demo

    # Create taste profile using Pydantic model
    profile_create = ProfileCreate(
        user_id=str(user.id),
        music=TasteDimension(**random_taste_dimension(MUSIC_ITEMS)),
        movies=TasteDimension(**random_taste_dimension(MOVIES_ITEMS)),
        books=TasteDimension(**random_taste_dimension(BOOKS_ITEMS)),
        tv_shows=TasteDimension(**random_taste_dimension(TV_ITEMS)),
        podcasts=TasteDimension(**random_taste_dimension(PODCASTS_ITEMS)),
        games=TasteDimension(**random_taste_dimension(GAMES_ITEMS)),
        food=TasteDimension(**random_taste_dimension(FOOD_ITEMS)),
        travel=TasteDimension(**random_taste_dimension(TRAVEL_ITEMS)),
        hobbies=TasteDimension(**random_taste_dimension(HOBBIES_ITEMS)),
        values=TasteDimension(**random_taste_dimension(VALUES_ITEMS)),
    )
    await profile_service.create_profile(profile_create)

    # Create emotional profile using Pydantic model
    emotional_create = EmotionalProfileCreate(
        user_id=str(user.id),
        big_five=BigFive(**random_big_five()),
        attachment=random_attachment(),
        conflict_style=random_conflict_style(),
        social_energy=random_social_energy(),
        easy_situations=random_easy_situations(),
        hard_situations=random_hard_situations(),
    )
    await emotional_service.create_emotional_profile(emotional_create)

    # Update preferences using Pydantic model (defaults created by AuthService.create_user)
    min_age = max(18, user.age - 10)
    max_age = min(99, user.age + 10)
    pref_update = PreferenceUpdate(
        min_age=min_age,
        max_age=max_age,
        genders_of_interest=["everyone"],
        cities_of_interest=[],
        max_distance_km=None,
    )
    await pref_service.update_preferences(str(user.id), pref_update)

    return user


async def seed_users(count: int = 50, shortlist_k: int = 10, simulation_runs: int = 50, like_user: bool = False, like_user_name: str = None):
    """Seed the database with demo users."""
    print(f"Seeding {count} demo users...")

    async for session in get_db():
        # Check if already seeded
        from sqlalchemy import select, func
        result = await session.execute(select(func.count(User.id)))
        existing_count = result.scalar()
        if existing_count >= count:
            print(f"Database already has {existing_count} users. Skipping seed.")
            return

        users = []
        for i in range(count):
            try:
                user = await create_demo_user(session, i)
                users.append(user)
                if (i + 1) % 10 == 0:
                    print(f"Created {i + 1} users...")
                    await session.commit()
            except Exception as e:
                print(f"Error creating user {i}: {e}")
                await session.rollback()

        await session.commit()
        print(f"Successfully created {len(users)} demo users!")

        # If --like-user flag is set (without name), create a mutual right swipe between first two users
        # If --like-user "<display name>" is provided, make 8 pre-seeded users already like that user
        if like_user or like_user_name:
            from freq_app.models.swipe import Swipe, SwipeDirection
            from freq_app.models.match import Match

            # Find target user
            target_user = None
            if like_user_name:
                for u in users:
                    if u.display_name == like_user_name:
                        target_user = u
                        break
                if not target_user:
                    print(f"User with display_name '{like_user_name}' not found, using first user instead.")
                    target_user = users[0] if users else None
            else:
                target_user = users[0] if users else None

            if target_user and len(users) >= 2:
                if like_user_name:
                    # Make 8 other users like the target user (invisible until mutual)
                    print(f"Making 8 users like {target_user.display_name}...")
                    like_count = 0
                    for user in users:
                        if user.id == target_user.id:
                            continue
                        if like_count >= 8:
                            break
                        # Create right swipe from other user to target (target hasn't swiped yet)
                        swipe = Swipe(swiper_id=user.id, swiped_id=target_user.id, direction=SwipeDirection.RIGHT)
                        session.add(swipe)
                        like_count += 1
                    print(f"Created {like_count} right swipes towards {target_user.display_name}")
                else:
                    # Original behavior: mutual like between first two users
                    user1, user2 = users[0], users[1]
                    swipe1 = Swipe(swiper_id=user1.id, swiped_id=user2.id, direction=SwipeDirection.RIGHT)
                    swipe2 = Swipe(swiper_id=user2.id, swiped_id=user1.id, direction=SwipeDirection.RIGHT)
                    session.add(swipe1)
                    session.add(swipe2)
                    match = Match(user_a_id=user1.id, user_b_id=user2.id)
                    session.add(match)
                    await session.commit()
                    print(f"Created mutual match between {user1.display_name} and {user2.display_name}")

        # Precompute pair scores using shortlist (top K per user by taste score)
        print(f"Precomputing pair scores with shortlist K={shortlist_k}...")
        matching_service = MatchingService(session)

        # First compute taste scores for ALL pairs (fast, no simulation)
        print("  Computing taste scores for all pairs...")
        for i, user1 in enumerate(users):
            for user2 in users[i+1:]:
                try:
                    await matching_service.get_or_create_pair_score(str(user1.id), str(user2.id))
                except Exception as e:
                    print(f"Error computing taste score for {user1.id}-{user2.id}: {e}")
            if i % 10 == 0:
                await session.commit()
        await session.commit()

        # Then run simulation only for top-K per user (shortlist)
        print(f"  Running simulation for top-{shortlist_k} per user...")
        from sqlalchemy import select, func
        from freq_app.models.pair_score import PairScore

        for user in users:
            # Get top K pairs for this user by taste_score
            result = await session.execute(
                select(PairScore)
                .where(
                    (PairScore.user_a_id == user.id) | (PairScore.user_b_id == user.id)
                )
                .order_by(PairScore.taste_score.desc())
                .limit(shortlist_k)
            )
            top_pairs = list(result.scalars().all())

            for pair_score in top_pairs:
                # Skip if already has simulation
                if pair_score.simulation_score is not None:
                    continue

                other_id = pair_score.user_b_id if pair_score.user_a_id == user.id else pair_score.user_a_id

                try:
                    emotional_a = await matching_service.emotional_service.get_emotional_profile(str(user.id))
                    emotional_b = await matching_service.emotional_service.get_emotional_profile(str(other_id))
                    if emotional_a and emotional_b:
                        await matching_service._run_simulation_stage2(
                            pair_score, emotional_a, emotional_b, num_runs=simulation_runs
                        )
                except Exception as e:
                    print(f"Error running simulation for {user.id}-{other_id}: {e}")

            await session.commit()

        await session.commit()
        print("Done!")

        # Print demo user commands for testing
        print("\n" + "="*60)
        print("DEMO USER COMMANDS FOR TESTING:")
        print("="*60)
        for i, u in enumerate(users[:3]):
            print(f"  User {i+1}: {u.display_name} (age {u.age}, {u.city}, {u.gender})")
            print(f"    Device secret: python -c \"import base64; from freq_app.services.auth import AuthService; from freq_app.core.database import get_db; import asyncio; print(base64.b64encode(open('.device_secret','wb').write(AuthService.generate_device_secret())).decode())\"")
        print("="*60)
        print("Seed commands:")
        print(f"  python -m freq_app.scripts.seed --users 20 --shortlist-k 10 --simulation-runs 50")
        print(f"  python -m freq_app.scripts.seed --users 20 --shortlist-k 10 --simulation-runs 50 --like-user \"{users[0].display_name if users else 'USERNAME'}\"")
        print("="*60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed demo users")
    parser.add_argument("--users", type=int, default=50, help="Number of users to create (default: 50)")
    parser.add_argument("--shortlist-k", type=int, default=10, help="Shortlist K for worker (default: 10)")
    parser.add_argument("--simulation-runs", type=int, default=50, help="Simulation runs for Stage 2 (default: 50)")
    parser.add_argument("--like-user", action="store_true", help="Create a mutual like between first two demo users for testing")
    parser.add_argument("--like-user-name", type=str, help="Make 8 pre-seeded users like this display name (invisible until mutual)")
    args = parser.parse_args()

    asyncio.run(init_db())
    asyncio.run(seed_users(args.users, args.shortlist_k, args.simulation_runs, args.like_user, args.like_user_name))