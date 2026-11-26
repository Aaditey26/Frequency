# Solnima — Python Edition

A local-first Python web application based on the public Solnima / Resonance website and the existing `compatibility_engine_final.py`.

## Run it

1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install dependencies:

   `python -m pip install -r requirements.txt`

4. Start the app:

   `python -m streamlit run app.py`

5. Open the local URL Streamlit prints (usually http://localhost:8501).

On macOS, use `python3` instead of `python` if needed.

## Included

- Solnima-style dark interface
- Profile creation and local SQLite persistence
- Ten-dimension compatibility engine (original engine preserved as `solnima_engine.py`)
- Mutual preference weights
- Discovery deck and side-by-side comparison
- Category breakdown and radar visualization
- Shared-interest and discovery recommendations
- Comparison history
- JSON and CSV exports
- Methodology page

## The ten scoring dimensions

1. Music Artists — IDF-weighted cosine
2. Album Depth — 70% Jaccard + 30% listening-depth similarity
3. Movie Taste — TF-IDF cosine
4. OTT Shows — 50% platform match + 50% Gaussian weekly-hours similarity (σ=5)
5. TV Series — 80% genre/universe cosine + 20% pace match
6. Hobbies — average pairwise cross-affinity
7. Sports — 50% played + 50% followed, with optional 0.15 rivalry deduction
8. Gaming Ecosystem — 40% hardware overlap + 60% focus similarity
9. Multiplayer — game-title Jaccard × 24-hour activity cosine (when schedules are available)
10. Board Games — 1 − absolute complexity difference / 4

The original engine also handles missing category data, confidence, profile completeness, mutual weights, recommendations, reports, and history.

## Data and privacy

Profiles are stored in `solnima_data.db` in this folder. This build is local-first; it does not create accounts or upload profiles to a cloud service. Anyone with access to this computer and folder may be able to access the database, so use a device account you control and keep backups private.

## Notes

This is a Python recreation of the public-facing experience and existing compatibility engine, not an automatic import of private Base44 database records or authentication. Existing Base44 users/profiles are not copied over.
