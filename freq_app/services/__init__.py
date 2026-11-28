"""Services package."""
from freq_app.services.auth import AuthService
from freq_app.services.profile import ProfileService
from freq_app.services.emotional import EmotionalProfileService
from freq_app.services.preference import PreferenceService
from freq_app.services.matching import MatchingService
from freq_app.services.feed import FeedService
from freq_app.services.swipe import SwipeService
from freq_app.services.match_service import MatchService
from freq_app.services.block import BlockService
from freq_app.services.report import ReportService

__all__ = [
    "AuthService",
    "ProfileService",
    "EmotionalProfileService",
    "PreferenceService",
    "MatchingService",
    "FeedService",
    "SwipeService",
    "MatchService",
    "BlockService",
    "ReportService",
]