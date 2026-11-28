"""API package."""
from freq_app.api.auth import router as auth_router
from freq_app.api.profile import router as profile_router
from freq_app.api.emotional import router as emotional_router
from freq_app.api.preferences import router as preferences_router
from freq_app.api.feed import router as feed_router
from freq_app.api.swipe import router as swipe_router
from freq_app.api.matches import router as matches_router
from freq_app.api.block import router as block_router
from freq_app.api.report import router as report_router

__all__ = [
    "auth_router",
    "profile_router",
    "emotional_router",
    "preferences_router",
    "feed_router",
    "swipe_router",
    "matches_router",
    "block_router",
    "report_router",
]