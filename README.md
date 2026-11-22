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

## Exporting Your Data

### From Spotify
1. **Official export**: Go to `Settings > Privacy > Download your data` on Spotify, request the "Extended streaming history" and "Your library" exports (JSON format)
2. **Third-party tools**:
   - [Exportify](https://exportify.netlify.app/) — web app to export playlists/liked songs to JSON/CSV
   - [Spotify Web API](https://developer.spotify.com/) — for programmatic access (requires app registration)
3. **Save as**: `my_spotify_export.json` or `my_spotify_tracks.csv`

### From Shelf.im
1. Go to your Shelf profile → Settings → Export Data
2. Choose **JSON** format (all three export formats are supported: structured, flat, alternative)
3. Save as: `my_shelf_export.json`

### Using Exports with the CLI
```bash
# Test importing your exports
compatibility-engine test-connectors --music my_spotify_export.json --shelf my_shelf_export.json

# Compare your Spotify profile with a friend's Shelf profile
compatibility-engine compare my_spotify_export.json my_shelf_export.json

# Or use the convenience alias
compatibility-engine compare-me --me my_spotify_export.json --other my_shelf_export.json
```

## New CLI Commands

### Profile Wizard
Interactive profile creation across all 11 categories:
```bash
compatibility-engine profile-wizard --name "Your Name" --out me.json
# Optionally import from CSV/text file:
compatibility-engine profile-wizard --name "Your Name" --out me.json --import my_list.txt
```

Input formats per category:
- **Songs**: `Song Name | Artist:10, Another Song | Artist2:8`
- **Albums**: `Album Name | Artist:10`
- **Artists**: `Artist Name:10`
- **Others (games, movies, etc.)**: `Item Name:10`

### Add Item
Append a single item to an existing profile:
```bash
compatibility-engine add me.json --category song "New Song | Artist:9"
compatibility-engine add me.json --category artist "Radiohead:10"
compatibility-engine add me.json --category game "Elden Ring:10"
compatibility-engine add me.json --category album "OK Computer | Radiohead:9" --out updated.json
```

### Compare Me
Convenience alias for comparing your profile against a friend:
```bash
compatibility-engine compare-me --me me.json --other friend.json
```

## Testing

```bash
pytest                    # Run all tests
pytest -v                 # Verbose
pytest tests/test_scorer.py  # Specific test file
pytest --cov=compatibility_engine  # With coverage
```

## License

MIT