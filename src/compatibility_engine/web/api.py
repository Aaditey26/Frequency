"""
FastAPI application for the Swipe Matcher web prototype.

Endpoints:
- POST /api/users - Create user
- GET /api/users - List users
- GET /api/users/{user_id} - Get user
- DELETE /api/users/{user_id} - Delete user
- POST /api/profiles/{user_id} - Create/update profile
- GET /api/profiles/{user_id} - Get profile
- GET /api/feed/{user_id} - Get next candidates (ranked by compatibility)
- POST /api/swipe - Record swipe, check for match
- GET /api/matches/{user_id} - Get user's matches
- GET /api/compatibility/{user_a_id}/{user_b_id} - Full compatibility report
- POST /api/seed - Create demo users
- POST /api/precompute - Precompute all compatibilities
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .models import create_database, Database
from .service import create_service, SwipeService


# Global service instance (for production use)
service: SwipeService | None = None
db: Database | None = None


def get_service() -> SwipeService:
    """Dependency to get the service instance."""
    global service
    if service is None:
        db = create_database()
        service = create_service()
    return service


def get_db() -> Database:
    """Dependency to get the database instance."""
    global db
    if db is None:
        db = create_database()
    return db


app = FastAPI(
    title="Swipe Matcher",
    description="Taste compatibility-based swipe matcher",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="src/compatibility_engine/web/static"), name="static")


# --- Request/Response Models ---

class UserCreate(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=50)
    display_name: str = Field(..., min_length=1, max_length=100)


class UserResponse(BaseModel):
    user_id: str
    display_name: str


class ProfileCreate(BaseModel):
    display_name: str | None = None
    games: str = ""
    movies: str = ""
    tv_series: str = ""
    ott_items: str = ""
    books: str = ""
    youtube_channels: str = ""
    artists: str = ""
    albums: str = ""
    songs: str = ""
    interests: str = ""
    hobbies: str = ""


class SwipeRequest(BaseModel):
    swiper_id: str
    target_id: str
    direction: str = Field(..., pattern="^(left|right)$")


class SwipeResponse(BaseModel):
    swipe: dict[str, Any]
    match: dict[str, Any] | None


class FeedCandidate(BaseModel):
    user_id: str
    display_name: str
    compatibility_score: float
    domain_scores: list[dict[str, Any]]
    shared_items: list[str]
    why: str


class MatchResponse(BaseModel):
    match_id: int
    matched_at: str
    other_user: dict[str, Any]
    compatibility_score: float
    shared_items: list[str]


class CompatibilityReportResponse(BaseModel):
    user_a: dict[str, Any]
    user_b: dict[str, Any]
    overall_score: float
    domain_scores: list[dict[str, Any]]
    top_song_pairs: list[dict[str, Any]]
    shared_items: list[str]
    complementary_a: list[str]
    complementary_b: list[str]


class SeedRequest(BaseModel):
    count: int = Field(default=30, ge=1, le=100)


# --- User Endpoints ---

@app.post("/api/users", response_model=UserResponse)
async def create_user(user: UserCreate, svc: SwipeService = Depends(get_service)):
    """Create a new user."""
    if svc.db.get_user(user.user_id):
        raise HTTPException(status_code=400, detail="User ID already exists")
    result = svc.create_user(user.user_id, user.display_name)
    return result


@app.get("/api/users", response_model=list[UserResponse])
async def list_users(svc: SwipeService = Depends(get_service)):
    """List all users."""
    return svc.list_users()


@app.get("/api/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, svc: SwipeService = Depends(get_service)):
    """Get user by ID."""
    user = svc.get_user(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.delete("/api/users/{user_id}")
async def delete_user(user_id: str, svc: SwipeService = Depends(get_service)):
    """Delete a user."""
    if not svc.delete_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "deleted"}


# --- Profile Endpoints ---

@app.post("/api/profiles/{user_id}")
async def upsert_profile(user_id: str, profile: ProfileCreate, svc: SwipeService = Depends(get_service)):
    """Create or update a user's profile."""
    if not svc.db.get_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")

    profile_data = profile.model_dump()
    result = svc.upsert_profile(user_id, profile_data)
    return result


@app.get("/api/profiles/{user_id}")
async def get_profile(user_id: str, svc: SwipeService = Depends(get_service)):
    """Get user's profile."""
    if not svc.db.get_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")

    profile = svc.get_profile(user_id)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


# --- Feed Endpoint ---

@app.get("/api/feed/{user_id}", response_model=list[FeedCandidate])
async def get_feed(user_id: str, limit: int = Query(default=10, ge=1, le=50), svc: SwipeService = Depends(get_service)):
    """Get next candidates for user's feed, ranked by compatibility."""
    if not svc.db.get_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")

    feed = svc.get_feed(user_id, limit)
    return feed


# --- Swipe Endpoint ---

@app.post("/api/swipe", response_model=SwipeResponse)
async def swipe(swipe_req: SwipeRequest, svc: SwipeService = Depends(get_service)):
    """Record a swipe and check for mutual match."""
    if not svc.db.get_user(swipe_req.swiper_id):
        raise HTTPException(status_code=404, detail="Swiper not found")
    if not svc.db.get_user(swipe_req.target_id):
        raise HTTPException(status_code=404, detail="Target not found")

    try:
        result = svc.swipe(swipe_req.swiper_id, swipe_req.target_id, swipe_req.direction)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- Matches Endpoint ---

@app.get("/api/matches/{user_id}", response_model=list[MatchResponse])
async def get_matches(user_id: str, svc: SwipeService = Depends(get_service)):
    """Get all matches for a user."""
    if not svc.db.get_user(user_id):
        raise HTTPException(status_code=404, detail="User not found")

    matches = svc.get_matches(user_id)
    return matches


# --- Compatibility Endpoint ---

@app.get("/api/compatibility/{user_a_id}/{user_b_id}", response_model=CompatibilityReportResponse)
async def get_compatibility(user_a_id: str, user_b_id: str, svc: SwipeService = Depends(get_service)):
    """Get full compatibility report between two users."""
    if not svc.db.get_user(user_a_id):
        raise HTTPException(status_code=404, detail="User A not found")
    if not svc.db.get_user(user_b_id):
        raise HTTPException(status_code=404, detail="User B not found")

    report = svc.get_compatibility_report(user_a_id, user_b_id)
    if not report:
        raise HTTPException(status_code=404, detail="Could not compute compatibility")
    return report


# --- Admin/Utility Endpoints ---

@app.post("/api/seed")
async def seed_users(request: SeedRequest, svc: SwipeService = Depends(get_service)):
    """Create demo users with varied tastes."""
    from .seed import seed_demo_users

    created = seed_demo_users(svc, request.count)
    return {"created": created, "count": len(created)}


@app.post("/api/precompute")
async def precompute_compatibilities(svc: SwipeService = Depends(get_service)):
    """Precompute compatibility scores for all user pairs."""
    count = svc.precompute_all_compatibilities()
    return {"computed_pairs": count}


# --- Frontend Routes ---

@app.get("/", response_class=HTMLResponse)
async def index():
    """Serve the main HTML page."""
    with open("src/compatibility_engine/web/templates/index.html", "r") as f:
        return f.read()


@app.get("/swipe", response_class=HTMLResponse)
async def swipe_page():
    """Serve the swipe page."""
    with open("src/compatibility_engine/web/templates/swipe.html", "r") as f:
        return f.read()


@app.get("/matches", response_class=HTMLResponse)
async def matches_page():
    """Serve the matches page."""
    with open("src/compatibility_engine/web/templates/matches.html", "r") as f:
        return f.read()


@app.get("/profile", response_class=HTMLResponse)
async def profile_page():
    """Serve the profile creation page."""
    with open("src/compatibility_engine/web/templates/profile.html", "r") as f:
        return f.read()


@app.get("/compatibility/{user_a_id}/{user_b_id}", response_class=HTMLResponse)
async def compatibility_page(user_a_id: str, user_b_id: str):
    """Serve the compatibility detail page."""
    with open("src/compatibility_engine/web/templates/compatibility.html", "r") as f:
        return f.read()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)