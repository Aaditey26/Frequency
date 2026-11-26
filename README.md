# Frequency - Emotional & Taste Compatibility Engine

A multi-dimensional compatibility engine combining taste profiles (games, movies, TV, books, music, interests, hobbies) with emotional profiles (personality, attachment style, conflict style, social energy, easy/hard situations, what helps) to simulate first dates and 90-day relationships.

## Features

- **Taste Profiles** — 11 categories with principled scoring (entity Jaccard + tag cosine, confidence adjustment, fuzzy threshold 0.90)
- **Emotional Profiles** — Big Five, attachment style, conflict style, social energy, easy/hard situations, what helps
- **Virtual Human Simulation** — Mood dynamics (mean-reverting), liking/comfort tracking
- **First Date Simulation** — Venue choice, conversation, awkward moments, ending
- **90-Day Relationship Simulation** — Calendar with dates, weekends, birthdays, busy weeks, disagreements
- **Batch Simulation** — 200+ seeded runs with Wilson confidence intervals, sensitivity analysis
- **Privacy-Preserving Reports** — Never reveals one person's hard/easy situations or traits to the other
- **Web Prototype** — FastAPI + SQLite swipe matcher (compatibility-engine web module)

## Quick Start

### Install Dependencies

```bash
pip install -e .
```

### CLI Usage

```bash
# Compare two taste profiles
frequency compare profile_a.json profile_b.json

# Create a profile interactively
frequency profile-wizard --name "Your Name" --out me.json

# Run emotional wizard
frequency emotional-wizard --profile me.json

# Simulate first date + 90-day relationship
frequency simulate --me a.json --other b.json --runs 200 --seed 42 --out report.json

# Run demo simulation
frequency simulate-demo
```

### Run the Web Server (Swipe Matcher)

```bash
uvicorn frequency.web.api:app --reload --host 0.0.0.0 --port 8000
```

Open in browser:
- **Landing page**: http://localhost:8000/
- **Profile form**: http://localhost:8000/profile
- **Swipe feed**: http://localhost:8000/swipe
- **Matches**: http://localhost:8000/matches

### Seed Demo Users (Web)

```bash
curl -X POST http://localhost:8000/api/seed -H "Content-Type: application/json" -d '{"count": 30}'
```

Or via the UI - the landing page has a "Seed Demo Users" button.

## Project Structure

```
src/frequency/
├── __init__.py              # Main exports
├── models.py                # Core data models (UserProfile, EmotionalProfile, etc.)
├── config.py                # Configuration classes
├── scoring.py               # Principled taste scoring algorithm
├── similarity.py            # Similarity functions
├── cli.py                   # CLI commands (frequency, compatibility-engine alias)
├── connectors/              # Music & Shelf connectors
├── emotional/               # Emotional profile & wizard
│   ├── __init__.py
│   ├── models.py            # EmotionalProfile, VirtualPerson
│   └── wizard.py            # Interactive emotional wizard
├── simulation/              # Date & relationship simulation
│   ├── __init__.py
│   ├── mood.py              # Mood dynamics
│   ├── date.py              # First date simulation
│   ├── relationship.py      # 90-day relationship simulation
│   ├── batch.py             # Batch runner with stats
│   └── config.py            # Simulation parameters
└── web/                     # Swipe Matcher web prototype
    ├── __init__.py
    ├── models.py
    ├── service.py
    ├── api.py
    ├── seed.py
    └── templates/
```

## Running Tests

```bash
# All tests
python -m pytest tests/ -v

# Web tests only
python -m pytest tests/web/ -v
```

## Architecture

- **Taste Engine**: Principled scoring from MATH.md (entity Jaccard + IDF-weighted tag cosine)
- **Emotional Engine**: New models for personality, social energy, easy/hard situations, what helps
- **Virtual Human**: Mood (mean-reverting SDE), liking/comfort, event responses
- **Simulation**: Seeded stochastic simulation with configurable parameters
- **Privacy**: Reports show only shared interests, scores, and neutral conversation starters
- **Web**: FastAPI + SQLite, plain HTML/JS frontend (no framework)

## License

MIT