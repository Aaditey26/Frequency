# Compatibility Engine - Swipe Matcher Web Prototype

A taste compatibility-based swipe matcher built on top of the Compatibility Engine. Features a FastAPI backend with SQLite, and a plain HTML/JS frontend (no framework).

## Features

- **User profiles** with 11 taste categories (games, movies, TV series, OTT, books, YouTube channels, artists, albums, songs, interests, hobbies)
- **Compatibility scoring** using the principled scoring algorithm from the compatibility engine
- **Swipe feed** ranked by compatibility score (highest first)
- **Mutual matching** - match created when both users swipe right
- **Compatibility caching** for fast feed performance
- **Seed command** to create ~30 realistic demo users
- **Full compatibility reports** with domain breakdowns, song pairs, shared/complementary items

## Quick Start

### Install Dependencies

```bash
pip install -e .
```

### Run the Server

```bash
uvicorn compatibility_engine.web.api:app --reload --host 0.0.0.0 --port 8000
```

### Open in Browser

- **Landing page**: http://localhost:8000/
- **Profile form**: http://localhost:8000/profile
- **Swipe feed**: http://localhost:8000/swipe
- **Matches**: http://localhost:8000/matches

### Seed Demo Users

```bash
curl -X POST http://localhost:8000/api/seed -H "Content-Type: application/json" -d '{"count": 30}'
```

Or via the UI - the landing page has a "Seed Demo Users" button.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/users` | Create user |
| GET | `/api/users` | List all users |
| GET | `/api/users/{user_id}` | Get user |
| DELETE | `/api/users/{user_id}` | Delete user |
| POST | `/api/profiles/{user_id}` | Create/update profile |
| GET | `/api/profiles/{user_id}` | Get profile |
| GET | `/api/feed/{user_id}` | Get swipe feed (ranked by compatibility) |
| POST | `/api/swipe` | Record swipe, check for match |
| GET | `/api/matches/{user_id}` | Get user's matches |
| GET | `/api/compatibility/{user_a_id}/{user_b_id}` | Full compatibility report |
| POST | `/api/seed` | Create demo users |
| POST | `/api/precompute` | Precompute all compatibilities |

## Profile Format

Profile fields accept comma-separated items with optional ratings (1-10):

```
Hades:10, Elden Ring:8, Celeste:7
Radiohead:10, Pink Floyd:9
Paranoid Android | Radiohead:10, Time | Pink Floyd:9
OK Computer | Radiohead:10
```

**Rating to affinity mapping:**
- 9-10: obsessed
- 7-8: enthusiast
- 5-6: regular
- 1-4: casual

## Project Structure

```
src/compatibility_engine/
├── __init__.py              # Exports including web module
├── models.py                # Core data models (UserProfile, etc.)
├── scoring.py               # Principled scoring algorithm
├── engine.py                # compute_compatibility()
└── web/
    ├── __init__.py          # Web module exports
    ├── models.py            # Database schema & operations
    ├── service.py           # Business logic (SwipeService)
    ├── api.py               # FastAPI application
    ├── seed.py              # 30 demo users with varied tastes
    └── templates/
        ├── index.html       # Landing page
        ├── profile.html     # Profile form (11 categories)
        ├── swipe.html       # Swipe cards with keyboard support
        ├── matches.html     # Matches list
        └── compatibility.html  # Full report page
```

## Running Tests

```bash
# All tests
python -m pytest tests/ -v

# Web tests only
python -m pytest tests/web/ -v
```

## Architecture

- **Database**: Plain `sqlite3` (no ORM) with tables for users, profiles, swipes, matches, compatibility_cache
- **Backend**: FastAPI with dependency injection for testability
- **Frontend**: Plain HTML/CSS/JS (no build step, no framework)
- **Compatibility**: Reuses existing `compute_compatibility()` with principled scoring (entity Jaccard + tag cosine, confidence adjustment, fuzzy threshold 0.90)

## License

MIT