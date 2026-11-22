# Multi-Domain Taste & Song Compatibility Engine

A modular Python library for comparing user taste profiles across multiple domains and computing compatibility scores with granular song-level analysis.

## Features

- **Multi-domain comparison**: Games, movies, TV series, books, music (artists, albums, songs), interests, hobbies, YouTube channels, OTT platforms
- **Configurable domain weights** with automatic normalization for missing categories
- **Exact/fuzzy entity matching** with ID/ISRC support
- **Metadata/tag/genre similarity** (Jaccard, cosine similarity)
- **Audio feature similarity** (tempo, energy, valence, danceability, acousticness, etc.)
- **Affinity/engagement weighting** (high-affinity items count more)
- **Pluggable connectors** for music apps (Spotify, Last.fm) and Shelf.im
- **CLI** for quick comparisons and song leaderboards
- **Well-tested** with pytest

## Installation

```bash
pip install -e .
# Or with dev dependencies:
pip install -e ".[dev]"
```

## Quick Start

```bash
# Create sample profiles
compatibility-engine create-sample examples/

# Compare two profiles
compatibility-engine compare examples/alex_music_lover.json examples/shelf_cyberpunk_fan.json

# Song compatibility leaderboard
compatibility-engine song-leaderboard examples/alex_music_lover.json examples/shelf_cyberpunk_fan.json

# Test connectors
compatibility-engine test-connectors --fixtures
```

## Python API

```python
from compatibility_engine import (
    compute_compatibility,
    create_music_fixture,
    create_shelf_fixture,
    UserProfile,
)

# Create or load profiles
profile_a = create_music_fixture("user_a").profile
profile_b = create_shelf_fixture("user_b").profile

# Compute compatibility
report = compute_compatibility(profile_a, profile_b)

print(f"Overall: {report.overall_score:.1f}%")
for ds in report.domain_scores:
    print(f"  {ds.domain.value}: {ds.score:.1f}% (weight: {ds.weight:.3f})")

# Song leaderboard
for pair in report.top_song_pairs[:5]:
    print(f"  {pair.song_a.name} ↔ {pair.song_b.name}: {pair.compatibility_score:.1f}%")
```

## Architecture

```
src/compatibility_engine/
├── models.py          # Pydantic data models (UserProfile, SongItem, etc.)
├── config.py          # Scoring configuration and domain weights
├── similarity.py      # Similarity computation utilities
├── scorer.py          # Core compatibility scoring engine
├── cli.py             # CLI entrypoint (typer + rich)
└── connectors/
    ├── base.py        # Base connector interface
    ├── music.py       # Music apps (Spotify, Last.fm, exports)
    └── shelf.py       # Shelf.im connector
```

## Configuration

Domain weights (defaults):
- Songs: 15%
- Artists: 12%
- Movies: 10%
- TV Series: 10%
- Games: 8%
- Books: 8%
- Albums: 8%
- OTT: 7%
- Interests: 7%
- YouTube: 5%
- Hobbies: 5%

Weights auto-normalize based on shared categories between users.

## Connectors

### Music Apps
- **Spotify Web API**: Requires `SPOTIFY_CLIENT_ID` and `SPOTIFY_CLIENT_SECRET` env vars
- **Last.fm API**: Requires `LASTFM_API_KEY` env var
- **JSON/CSV exports**: Parse local export files from any music service

### Shelf.im
- **Export parsing**: Parse Shelf JSON exports (structured, flat, or alternative formats)
- **HTTP adapter**: Extensible base for future API integration (with auth, retry, timeout handling)
- **Fixtures**: Realistic test data for all Shelf categories

## Testing

```bash
pytest                    # Run all tests
pytest -v                 # Verbose
pytest tests/test_scorer.py  # Specific test file
pytest --cov=compatibility_engine  # With coverage
```

## License

MIT