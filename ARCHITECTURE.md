# Frequency Dating App - Architecture Document

## Overview

Frequency is a multi-user dating app backend built with FastAPI, SQLAlchemy 2.0, and PostgreSQL/SQLite. It features a two-stage matching pipeline combining taste-based compatibility (Stage 1) with a 90-day relationship simulation (Stage 2) adapted from the Frequency simulation engine.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        FastAPI Application                       │
├─────────────────────────────────────────────────────────────────┤
│  Auth API    Profile API    Emotional API    Preferences API     │
│  Feed API    Swipe API      Matches API      Block/Report API   │
├─────────────────────────────────────────────────────────────────┤
│                        Service Layer                             │
│  AuthService  ProfileService  EmotionalService  PreferenceService│
│  MatchingService  FeedService  SwipeService  MatchService       │
│  BlockService  ReportService                                       │
├─────────────────────────────────────────────────────────────────┤
│                        Data Layer                                │
│  SQLAlchemy 2.0 Models (User, Profile, EmotionalProfile,        │
│  Preference, Swipe, Match, PairScore, Block, Report)            │
├─────────────────────────────────────────────────────────────────┤
│                        Database                                  │
│  PostgreSQL (production) / SQLite (development)                 │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Authentication (`freq_app/services/auth.py`)

- **Password Hashing**: bcrypt with 12 rounds
- **JWT Tokens**: HS256 algorithm, 7-day access tokens, 30-day refresh tokens
- **Magic Links**: Placeholder for email-based passwordless login
- **Token Validation**: Type-checked (access vs refresh)

### 2. User Profiles

#### Taste Profile (`freq_app/models/profile.py`, `freq_app/services/profile.py`)
- 10 dimensions: music, movies, books, tv_shows, podcasts, games, food, travel, hobbies, values
- Each dimension: items (list) + weights (1-5 per item)
- **Input Hash**: SHA256 of canonical profile data for cache invalidation
- **Frequency Conversion**: `weight_to_affinity(1-5 → 0.1-1.0)`

#### Emotional Profile (`freq_app/models/emotional.py`, `freq_app/services/emotional.py`) - **PRIVATE**
- Big Five personality traits (0.0-1.0)
- Attachment style (secure/anxious/avoidant/disorganized)
- Conflict style (pursue/withdraw/escalate/need_space_first/check_in_gently)
- Social energy (recharges_alone/with_others, group_comfort, one_on_one_preference)
- Easy situations (list of strings)
- Hard situations (list of {situation, trait_rating 1-5, what_helps})
- **Never exposed to other users** - only used for simulation

#### Preferences (`freq_app/models/preference.py`, `freq_app/services/preference.py`)
- Age range (min/max)
- Genders of interest (men/women/nonbinary/everyone)
- Cities of interest (empty = all)
- Max distance (future use)

### 3. Matching Pipeline

#### Stage 1: Taste Compatibility (`MatchingService._compute_taste_score`)
- **Algorithm**: Mutual affinity overlap across 10 dimensions
- For each dimension: Σ(affinity_a[item] × affinity_b[item]) / common_items_count
- Average across dimensions with common items
- **Score Range**: 0-100
- **Always Available**: Computed synchronously

#### Stage 2: 90-Day Simulation (`MatchingService._run_simulation_stage2`)
- **Trigger**: Both users have emotional profiles + `ENABLE_SIMULATION_STAGE2=true`
- **Engine**: Frequency simulation (Ornstein-Uhlenbeck mood dynamics)
- **Runs**: Configurable (default 100)
- **Output**: Good run rate %, Wilson confidence interval
- **Async**: Background worker in production (sync for development)
- **Cache**: Stored in `PairScore` with input hashes

#### PairScore Model (`freq_app/models/pair_score.py`)
- **Canonical Ordering**: `user_a_id < user_b_id` (UUID comparison)
- **Input Hashes**: profile_a_hash, profile_b_hash, emotional_a_hash, emotional_b_hash
- **Scores**: taste_score, simulation_score, simulation_ci_low/high, simulation_runs
- **Provisional Flag**: True = taste only, False = simulation complete
- **Auto-Invalidation**: Recomputed when any input hash changes

### 4. Feed Generation (`FeedService`)

#### Rank-Weighted Sampling
- Candidates pre-sorted by best score (simulation > taste)
- **Exploitation** (80%): Weighted by rank (weight = 1/(rank+1))
- **Exploration** (20%): Random sample from remaining candidates
- **Exclusions**: Self, swiped, matched, blocked (both directions)

#### Feed Item
- User public info (id, first_name, age, city, gender)
- Taste profile (10 dimensions)
- Scores: taste_score, simulation_score, CI
- Match reasons (shared interests, compatibility %)

### 5. Swipe & Match (`SwipeService`, `MatchService`)

#### Swipe
- **Idempotent**: UniqueConstraint(swiper_id, swiped_id) - updates direction
- **Directions**: left (pass), right (like)
- **Self-Swipe Prevention**: Application-level check

#### Match
- **Mutual Detection**: Both users swipe right on each other
- **Canonical Ordering**: Same as PairScore (user_a_id < user_b_id)
- **Soft Delete**: `unmatched_at` timestamp for history
- **Cascade**: Blocking removes match

### 6. Safety Features

#### Block (`BlockService`)
- Bidirectional exclusion from feed, swipes, matches
- Removes existing match
- Reason field for reporting context

#### Report (`ReportService`)
- Reasons: harassment, spam, fake_profile, inappropriate_content, scam, other
- Status: pending, reviewed, dismissed, action_taken
- Admin review workflow

## Database Schema

### Key Tables

```sql
users                    -- Core user accounts (display_name, device_secret_hash, recovery_code_hash, age, city, gender, is_active, is_verified, created_at)
profiles                 -- 10-dimension taste profiles (JSONB)
emotional_profiles       -- Private emotional data (JSONB)
preferences              -- Matching preferences
swipes                   -- User swipe actions (unique per pair)
matches                  -- Mutual matches (canonical ordering)
pair_scores              -- Cached compatibility scores
blocks                   -- User blocks (bidirectional)
reports                  -- User reports
```

### Critical Indexes
- `users(email)` - Unique, login lookup
- `users(city, is_active)` - Feed filtering
- `swipes(swiper_id, created_at)` - Swipe history
- `swipes(swiped_id, direction)` - Mutual match detection
- `pair_scores(user_a_id)`, `pair_scores(user_b_id)` - Score lookup
- `pair_scores(simulation_score)` - Feed ranking
- `blocks(blocker_id)`, `blocks(blocked_id)` - Block checks
- `matches(user_a_id)`, `matches(user_b_id)` - Match lookup

### Canonical Pair Ordering
All pair tables (matches, pair_scores, swipes) use `user_a_id < user_b_id` (UUID comparison) to ensure symmetric queries return the same record.

## Configuration (`freq_app/core/config.py`)

| Setting | Default | Description |
|---------|---------|-------------|
| `DATABASE_URL` | sqlite+aiosqlite:///./frequency.db | Database connection |
| `SECRET_KEY` | dev-secret | JWT signing key |
| `STAGE1_SHORTLIST_K` | 100 | Stage 1 candidate pool |
| `STAGE2_SIMULATION_RUNS` | 100 | Monte Carlo runs (production) |
| `SIMULATION_SEED` | 42 | Reproducible simulation |
| `SATISFACTION_THRESHOLD` | 0.45 | Simulation success threshold |
| `FEED_EXPLORATION_SHARE` | 0.2 | Exploration % in feed |
| `ENABLE_SIMULATION_STAGE2` | true | Enable Stage 2 |
| `CORS_ORIGINS` | ["http://localhost:3000"] | Frontend origins |

## Stage 2 Simulation Worker Configuration (`WorkerConfig`)

| Setting | Default | Description |
|---------|---------|-------------|
| `batch_size` | 20 | Pairs per batch |
| `simulation_runs` | 50 | Runs per pair (demo/seed: 50, production: 200) |
| `batch_interval` | 1.0s | Delay between batches |
| `active_user_days` | 7 | Priority window for active users |
| `max_batch_time` | 30s | Max time per batch (non-blocking) |
| `shortlist_k` | 20 | Top pairs per user for Stage 2 |

## Benchmark Results (Simulation Worker)

**Environment**: Python 3.14, SQLite, 100 pairs processed
- **Average time per pair**: 0.543s (50 simulation runs)
- **200-user seed projection** (shortlist K=20 = 4,000 pairs): ~36 minutes
- **200-user full projection** (all 19,900 pairs): ~180 minutes (3 hours)
- **Production recommendation**: Use K=20 shortlist, 50 runs for demo/seed, 200 runs for production

## API Endpoints

### Auth (Quick Start Prototype)
- `POST /auth/quick-start` - Create account with display name, age, gender, city, invite code, 18+ confirmation. Returns device_secret, recovery_code, access_token, refresh_token.
- `POST /auth/device-secret` - Authenticate with device secret. Returns access_token, refresh_token.
- `POST /auth/recover` - Recover account with display_name + recovery_code. Returns new device_secret, new recovery_code, access_token, refresh_token.
- `POST /auth/refresh` - Refresh access token
- `GET /auth/me` - Current user profile
- `POST /auth/logout` - Logout (client-side)
- `DELETE /auth/me` - Delete account and all data

### Profile
- `GET /profile` - Get my taste profile
- `POST /profile` - Create taste profile
- `PATCH /profile` - Update taste profile
- `DELETE /profile` - Delete taste profile
- `GET /profile/{user_id}` - Get matched user's profile with score

### Emotional (Private)
- `GET /emotional` - Get my emotional profile
- `POST /emotional` - Create emotional profile
- `PATCH /emotional` - Update emotional profile
- `DELETE /emotional` - Delete emotional profile

### Preferences
- `GET /preferences` - Get my preferences
- `POST /preferences` - Create preferences
- `PATCH /preferences` - Update preferences

### Feed
- `GET /feed` - Get personalized feed (paginated)
- `GET /feed/{user_id}/preview` - Single profile preview

### Swipe
- `POST /swipe` - Swipe left/right
- `GET /swipe/history` - Swipe history

### Matches
- `GET /matches` - List my matches
- `POST /matches/unmatch` - Unmatch
- `GET /matches/{match_id}` - Match details

### Block
- `POST /block` - Block user
- `DELETE /block/{user_id}` - Unblock user
- `GET /block` - List blocked users

### Report
- `POST /report` - Report user
- `GET /report` - List reports (admin)

## Data Flow

### Quick Start → Feed
```
1. POST /auth/quick-start {display_name, age, gender, city, invite_code, confirmed_adult}
   → Validate invite code (dev mode: default "dev-invite-123", non-dev: must be set in env)
   → Generate device_secret (32 bytes), hash with SHA-256
   → Generate recovery_code, hash with SHA-256
   → Create User + default Preferences
   → Return device_secret, recovery_code, access_token, refresh_token
2. POST /profile (taste)
   → Create Profile + compute input_hash
3. POST /emotional (optional)
   → Create EmotionalProfile + compute input_hash
4. GET /feed
   → MatchingService.get_candidates_for_feed()
      → Join users + profiles + pair_scores
      → Apply preferences + exclusions
      → Order by score
   → FeedService._rank_weighted_sample()
   → Return FeedResponse
```

### Swipe → Match
```
1. POST /swipe {swiped_user_id, direction: right}
   → SwipeService.swipe()
      → Upsert Swipe (idempotent)
      → Check reverse swipe (other user → me, right)
      → If mutual: MatchService._create_match()
         → Canonical ordering
         → Insert Match
      → Return SwipeResponse {is_match, match_id}
```

### Profile Update → Score Recompute
```
1. PATCH /profile or PATCH /emotional
   → Service.update_*()
      → Compute new input_hash
      → If changed: MatchingService.recompute_all_scores_for_user()
         → For each other user: get_or_create_pair_score(force_refresh=True)
```

## Background Worker (Production)

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   API Server    │────▶│  Message Queue  │────▶│  Worker Pool    │
│                 │     │  (Redis/Rabbit) │     │                 │
│ - Receives      │     │                 │     │ - Dequeues      │
│   profile       │     │ - Job:          │     │ - Runs          │
│   updates       │     │   pair_score    │     │   simulation    │
│ - Enqueues      │     │   recompute     │     │ - Updates       │
│   jobs          │     │ - Priority:     │     │   PairScore     │
└─────────────────┘     │   high/low      │     └─────────────────┘
                        └─────────────────┘
```

**Job Types**:
- `recompute_pair_score(user_a, user_b, priority=high)` - After mutual swipe
- `recompute_all_for_user(user_id, priority=low)` - After profile update
- `daily_batch_recompute()` - Nightly refresh

### Scaling Considerations

The current single-worker design with SQLite is suitable for development and small-scale deployments (up to ~5,000 users). Beyond that:

1. **Database**: Migrate to PostgreSQL with connection pooling (PgBouncer)
2. **Workers**: Run multiple SimulationWorker instances behind a message queue (Redis/RabbitMQ)
   - Each worker processes independent pairs (no shared state)
   - Horizontal scaling: add workers to reduce batch latency
   - Partition by user_id hash for deterministic assignment
3. **Queue Priority**: High-priority (mutual swipe) vs low-priority (profile update, daily batch)
4. **Caching**: Add Redis cache for feed generation and hot pair scores
5. **Database Indexes**: Ensure composite indexes on `pair_scores(user_a_id, simulation_score)` and `pair_scores(user_b_id, simulation_score)` for feed queries
6. **Async Processing**: Move all heavy computation (simulation, recompute) off API thread

**Projected Worker Count**:
- 5,000 users: 1-2 workers (shortlist K=20)
- 20,000 users: 4-8 workers
- 100,000 users: 20+ workers with partitioned queues

## Security Considerations

1. **Device Secret Security**: SHA-256 hashed, 32 bytes (256 bits) entropy
2. **JWT Security**: Short-lived access tokens, secure refresh rotation
3. **Data Privacy**: Emotional profile never in API responses
4. **Authorization**: All endpoints require valid JWT
5. **Input Validation**: Pydantic v2 on all requests
6. **SQL Injection**: SQLAlchemy ORM with parameterized queries
7. **CORS**: Restricted to configured origins
8. **Rate Limiting**: Swipe rate limit (configurable)

## Prototype Security Model

This section documents the security model for the friends-only prototype. It is intentionally simpler than production-grade security and documents what is deliberately NOT implemented yet.

### What the Device Secret Protects

- **Identity**: The device secret is the sole credential. It is a 32-byte (256-bit) random value generated server-side and returned once at account creation.
- **Authentication**: All API requests require `Authorization: Bearer <access_token>` where the access token is obtained by presenting the device secret to `/auth/device-secret`.
- **Storage**: The device secret is stored in the user's localStorage (browser) and should be copied to a password manager. The server stores only SHA-256(device_secret).
- **Scope**: With the device secret, a user can read/write their own profile, preferences, emotional profile, swipes, matches, blocks, and reports. They CANNOT read other users' private data (emotional profiles, device secrets, recovery codes).

### What the Invite Code Protects

- **Access Control**: The invite code (`APP_INVITE_CODE` env var) gates who can create accounts. In dev mode (`IS_DEV_MODE=true`), the default "dev-invite-123" works. In production mode (`IS_DEV_MODE=false`), the env var MUST be set to a non-default value.
- **No Rate Limiting**: There is no rate limiting on quick-start or device-secret endpoints in the prototype. The invite code is the primary abuse barrier.
- **No Email Verification**: No email is collected, so no verification loop exists. The invite code is the only proof of "invited" status.

### What Is Deliberately NOT Implemented Yet

| Feature | Status | Reason |
|---------|--------|--------|
| **Passwords / Email+Password Auth** | Removed | Replaced by device secret flow |
| **Email Verification / Magic Links** | Removed | No email collected |
| **Account Recovery via Email** | Not implemented | Optional recovery code (one-time) replaces this |
| **Moderation Tools** | Minimal | Block/report endpoints exist; no admin dashboard or automated moderation |
| **Rate Limiting** | Swipes only | No rate limiting on auth endpoints (invite code is the gate) |
| **Device Secret Rotation** | Not implemented | Device secret is permanent; recovery code generates new one |
| **Multi-Device Sync** | Not implemented | Device secret works on multiple devices but no sync protocol |
| **Session Management** | Basic | 7-day access tokens, 30-day refresh; no device tracking or revocation list |
| **Audit Logging** | None | No audit trail for auth events |
| **CAPTCHA / Bot Protection** | None | Invite code is the only barrier |
| **Account Lockout** | None | Failed auth attempts not tracked |
| **2FA / WebAuthn** | None | Prototype scope |
| **Password Reset Flow** | Replaced | Recovery code flow (one-time use) |
| **Data Export / GDPR** | None | `DELETE /auth/me` deletes all data |
| **Encryption at Rest** | None | SQLite file; production would use PostgreSQL + encryption |
| **Secrets Management** | .env file | Production should use secret manager |

### Recovery Code Flow (Optional)

- Generated once at account creation alongside device secret
- SHA-256 hashed on server (`recovery_code_hash`)
- One-time use: `POST /auth/recover {display_name, recovery_code}` returns new device secret + new recovery code
- Old device secret and recovery code are invalidated
- User must save the new credentials immediately
- If lost: account is unrecoverable (by design for prototype)

### Threat Model Summary

| Threat | Mitigation | Gap |
|--------|------------|-----|
| Uninvited sign-ups | Invite code required | None if code leaked |
| Device secret theft (localStorage) | User responsibility to save securely | No rotation, no device binding |
| Device secret theft (network) | HTTPS required in production | None in dev (HTTP) |
| Brute force device secret | 256-bit entropy | No rate limiting on auth |
| Recovery code theft | One-time use, generates new secret | No notification to user |
| Emotional data leak | Never in API responses, separate table | Simulation runs access it (server-side only) |
| SQL injection | SQLAlchemy ORM | None |
| XSS | No user-generated HTML rendered | Content sanitization needed for production |
| CSRF | JWT in Authorization header (not cookies) | None |
| Replay attacks | Short-lived access tokens (7d) | No nonce/challenge |

### Production Hardening Checklist

Before promoting beyond friends-only prototype:
1. [ ] Add rate limiting on `/auth/quick-start` and `/auth/device-secret`
2. [ ] Implement device secret rotation / multi-device management
3. [ ] Add audit logging for auth events
4. [ ] Add account lockout after failed attempts
5. [ ] Implement WebAuthn / passkeys for recovery
6. [ ] Add CAPTCHA or proof-of-work for quick-start
7. [ ] Move secrets to secret manager (not .env)
8. [ ] Enable encryption at rest (PostgreSQL + TDE)
9. [ ] Add moderation dashboard and automated spam detection
10. [ ] Implement session revocation / device tracking
11. [ ] Add data export / GDPR compliance
12. [ ] Security audit / penetration test

## Privacy Rules (Critical - Never Violate)

The following data is **PRIVATE** and must **NEVER** be exposed to other users or in any API response except to the owning user:

| Data Type | Fields | Exposure |
|-----------|--------|----------|
| **Big Five Personality** | openness, conscientiousness, extraversion, agreeableness, neuroticism | Self only |
| **Attachment Style** | secure, anxious, avoidant, disorganized scores | Self only |
| **Conflict Style** | pursue, withdraw, escalate, need_space_first, check_in_gently | Self only |
| **Social Energy** | recharges_alone, recharges_with_others, group_comfort, one_on_one_preference | Self only |
| **Easy Situations** | List of energy-giving situations with ratings | Self only |
| **Hard Situations** | situation, trait_rating (1-5), what_helps | **SELF ONLY** |
| **What Helps** | Action + rating from hard situations | Self only |

### Enforcement Mechanisms

1. **Database Separation**: `emotional_profiles` table separate from `profiles`
2. **API Design**: No endpoints return emotional data for other users
3. **Schema Exclusion**: Feed/Profile schemas (`FeedItem`, `ProfileResponse`, `ProfileWithScore`) have NO emotional fields
4. **Simulation-Only Access**: `EmotionalProfileService.profile_to_frequency_emotional_profile()` called ONLY in `MatchingService._run_simulation_stage2()`
5. **Test Coverage**: `tests/test_matching_privacy.py` validates:
   - Emotional profile never in feed responses
   - Emotional profile only accessible by owner
   - Hard situations with trait_rating and what_helps never shared
   - `what_helps` field never exposed via any API

### What IS Shared (Public Compatibility Data)

- `taste_score` (0-100): Mutual affinity overlap across 10 dimensions
- `simulation_score` (0-100): % of 90-day runs that succeeded (Wilson CI)
- `simulation_ci_low/high`: Confidence interval bounds
- Match reasons: Shared interests (e.g., "Both love Rock music", "Both enjoy Sci-Fi movies")
- These are **aggregated scores** and **taste-based reasons only** - no emotional traits exposed

## Deployment

### Development
```bash
# Install dependencies
pip install -r requirements.txt

# Run migrations (Alembic)
alembic upgrade head

# Seed demo data
python -m freq_app.scripts.seed

# Start server
uvicorn freq_app.main:app --reload
```

### Production
```bash
# PostgreSQL database
DATABASE_URL=postgresql+asyncpg://user:pass@host/frequency

# Strong secret key
SECRET_KEY=$(openssl rand -hex 32)

# Disable debug
DEBUG=false

# Enable simulation
ENABLE_SIMULATION_STAGE2=true

# Run with Gunicorn + Uvicorn workers
gunicorn freq_app.main:app -w 4 -k uvicorn.workers.UvicornWorker
```

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_auth.py -v

# Run with coverage
pytest tests/ --cov=freq_app --cov-report=html
```

### Test Coverage Areas
- Authorization (auth required, ownership checks)
- Privacy (emotional data never exposed)
- Score Symmetry (A-B == B-A)
- Feed Ranking (score ordering, exploration)
- Recompute Triggers (profile update → score refresh)
- Mutual Match Detection (bidirectional right swipe)
- Swipe Idempotency (update not duplicate)
- Exclusions (swiped, matched, blocked)

## Future Enhancements

1. **Real-time**: WebSocket for live feed updates, match notifications
2. **Location**: PostGIS for distance-based filtering
3. **Photos**: S3-compatible storage with moderation
4. **Messaging**: In-app chat after match
5. **ML Ranking**: Learn from swipe/feedback data
6. **A/B Testing**: Framework for feed algorithm experiments
7. **Analytics**: Event pipeline for funnel analysis