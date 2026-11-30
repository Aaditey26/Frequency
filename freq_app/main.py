"""Frequency Dating App - FastAPI Backend."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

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

# Health check (before SPA catch-all)
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "frequency-api"}

# Serve static files (PWA)
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    # Mount static files at /assets for Vite build output, and /static for other static files
    app.mount("/assets", StaticFiles(directory=os.path.join(static_dir, "assets")), name="assets")
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

    # Root - serve PWA
    @app.get("/")
    async def root():
        """Root endpoint - serve PWA."""
        index_path = os.path.join(static_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return {
            "name": "Frequency Dating App API",
            "version": "0.1.0",
            "description": "Taste-based matching with 90-day relationship simulation",
        }

    # PWA static files at root paths (service worker, manifest, icons)
    @app.get("/sw.js")
    async def service_worker():
        sw_path = os.path.join(static_dir, "sw.js")
        if os.path.exists(sw_path):
            return FileResponse(sw_path, media_type="application/javascript")
        return JSONResponse({"detail": "Not found"}, status_code=404)

    @app.get("/manifest.json")
    async def manifest():
        manifest_path = os.path.join(static_dir, "manifest.json")
        if os.path.exists(manifest_path):
            return FileResponse(manifest_path, media_type="application/manifest+json")
        return JSONResponse({"detail": "Not found"}, status_code=404)

    # Icons
    @app.get("/icons/{icon_path:path}")
    async def icons(icon_path: str):
        icon_file = os.path.join(static_dir, "icons", icon_path)
        if os.path.exists(icon_file):
            return FileResponse(icon_file)
        return JSONResponse({"detail": "Not found"}, status_code=404)

    # Stylesheet at root path
    @app.get("/styles.css")
    async def stylesheet():
        css_path = os.path.join(static_dir, "styles.css")
        if os.path.exists(css_path):
            return FileResponse(css_path, media_type="text/css")
        return JSONResponse({"detail": "Not found"}, status_code=404)

    # SPA catch-all for client-side routes (must be last)
    @app.get("/{path:path}")
    async def serve_spa(path: str):
        """Serve SPA for all non-API routes."""
        # Skip API routes and static assets - return 404 for unknown API paths
        if path.startswith("api/") or path.startswith("auth/") or path.startswith("profile/") or \
           path.startswith("emotional/") or path.startswith("preferences/") or path.startswith("feed/") or \
           path.startswith("swipe/") or path.startswith("matches/") or path.startswith("block/") or \
           path.startswith("report/") or path.startswith("health") or path.startswith("static/") or \
           path.startswith("assets/") or path.startswith("sw.js") or path.startswith("manifest.json") or \
           path.startswith("icons/") or path.startswith("styles.css"):
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Not found"}, status_code=404)

        # Serve index.html for SPA routes
        index_path = os.path.join(static_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        return JSONResponse({"detail": "Not found"}, status_code=404)