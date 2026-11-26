"""
Web prototype module for the Swipe Matcher.
"""

from .models import Database, create_database, User, Profile, Swipe, Match, CompatibilityCacheEntry
from .service import SwipeService, create_service
from .seed import seed_demo_users

__all__ = [
    "Database",
    "create_database",
    "User",
    "Profile",
    "Swipe",
    "Match",
    "CompatibilityCacheEntry",
    "SwipeService",
    "create_service",
    "seed_demo_users",
]