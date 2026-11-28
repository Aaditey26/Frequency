"""Frequency Dating App - FastAPI Backend."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from freq_app.core.config import settings
from freq_app.core.database import init_db, close_db
from freq_app.api import (
    auth_router,
    profile_router,
    emotional_router,
    preferences_router,
    feed_router,
    swipe_router,
    matches_router,
    block_router,
    report_router,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


app = FastAPI(
    title="Frequency Dating App",
    description="Multi-user dating app with taste-based matching and 90-day relationship simulation",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(emotional_router)
app.include_router(preferences_router)
app.include_router(feed_router)
app.include_router(swipe_router)
app.include_router(matches_router)
app.include_router(block_router)
app.include_router(report_router)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "frequency-api"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "Frequency Dating App API",
        "version": "0.1.0",
        "description": "Taste-based matching with 90-day relationship simulation",
    }