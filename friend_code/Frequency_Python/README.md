# Frequency — Python Edition

A local-first Python web application based on the original taste-profile code by [PLACEHOLDER: friend's name/handle].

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

- Frequency-style dark interface
- Profile creation and local SQLite persistence
- Ten-dimension compatibility engine (original engine preserved as `frequency_engine.py`)
- Mutual preference weights
- Discovery deck and side-by-side comparison
- Category breakdown and radar visualization
- Shared-interest and discovery recommendations
- Comparison history
- JSON and CSV exports
- Methodology page
- **Emotional Profile** — personality traits, social energy, easy/hard situations, and what helps
- **Chemistry Simulation** — 90-day relationship simulation (Frequency integration) with 200-run Monte Carlo, progress bar, and caching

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

## Emotional Profile & Chemistry (Frequency Integration)

### Emotional Profile Page
Each user can now complete an emotional profile with:
- **Personality** — Big Five traits (openness, conscientiousness, extraversion, agreeableness, neuroticism; 1–10), attachment style (secure/anxious/avoidant/disorganized), conflict style (talk-it-out/need-space-first/de-escalate/escalate/stonewall)
- **Social Energy** — how good time with people feels (1–10), alone time needed (1–10), desired meet frequency (1–10)
- **Easy Situations** — situations that feel comfortable with a partner (e.g., "quiet dinners", "co-gaming")
- **Hard Situations** — situations that feel difficult (e.g., "loud crowds", "being ignored") — **private, never shown to the other person**
- **What Helps** — actions a partner can take when things are hard (e.g., "give me space", "reassure me") — **private, never shown to the other person**

All fields are optional. A prominent privacy notice explains that **hard situations, what-helps, and trait ratings are never shared with the other person** — only aggregate simulation results and common hard moments (where both people marked the same situation as hard) are surfaced.

### Chemistry Page
After both users complete their profiles, the Chemistry page runs a **90-day relationship simulation** using the Frequency engine:
- Maps Frequency's 10 taste categories → Frequency's unified media/activity profile
- Maps Frequency importance weights (1–5) → Frequency affinity weights (0.1–1.0)
- Uses each person's emotional profile to create Virtual Persons with mean-reverting mood dynamics (Ornstein-Uhlenbeck)
- Simulates daily events (shared activities, conflicts, support moments) over 90 days
- Runs **200 Monte Carlo simulations** with a real-time progress bar
- **Caches results** keyed by (profile version hash, seed, runs, thresholds) for instant re-runs

### Results Display
- **Chance it goes well (simulated) with Wilson 95% CI** — probability the relationship stays healthy, with confidence interval
- **Weekly satisfaction curves** — mean satisfaction per week for both people over 90 days
- **Top factors by effect size** — positive and negative drivers (e.g., "shared hobbies: +0.18", "mismatched conflict style: −0.12")
- **Common hard moments** — only situations *both* people marked as hard
- **Conversation starters** — personalized prompts based on complementary profiles
- **Disclaimer** — "This is a simulation, not a prediction. It models patterns, not individuals."

### Data and privacy

Profiles are stored in `frequency_data.db` in this folder. This build is local-first; it does not create accounts or upload profiles to a cloud service. Anyone with access to this computer and folder may be able to access the database, so use a device account you control and keep backups private.

**Emotional data privacy:** Hard situations, what-helps details, and individual trait ratings are stored in the database but are **never exposed to the other person**. Only the simulation summary (which only includes *common* hard moments and aggregate factors) is visible to both parties.

## Notes

This is a Python recreation of the public-facing experience and existing compatibility engine, not an automatic import of private Base44 database records or authentication. Existing Base44 users/profiles are not copied over.

**Original taste-profile code by [PLACEHOLDER: friend's name/handle].**