"""Models package."""
from __future__ import annotations
from freq_app.models.user import User
from freq_app.models.profile import Profile
from freq_app.models.emotional import EmotionalProfile
from freq_app.models.preference import Preference
from freq_app.models.swipe import Swipe
from freq_app.models.match import Match
from freq_app.models.pair_score import PairScore
from freq_app.models.block import Block
from freq_app.models.report import Report

__all__ = [
    "User",
    "Profile",
    "EmotionalProfile",
    "Preference",
    "Swipe",
    "Match",
    "PairScore",
    "Block",
    "Report",
]