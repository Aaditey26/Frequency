"""
Emotional Profile Module for Frequency.

Provides EmotionalProfile, VirtualPerson, and the interactive emotional wizard.
"""

from .models import (
    AttachmentStyle,
    ConflictStyle,
    BigFiveTrait,
    PersonalityProfile,
    SocialEnergy,
    SituationRating,
    WhatHelpsRating,
    EmotionalProfile,
    VirtualPerson,
    DEFAULT_EASY_SITUATIONS,
    DEFAULT_HARD_SITUATIONS,
    DEFAULT_WHAT_HELPS,
    EASY_SITUATION_LABELS,
    HARD_SITUATION_LABELS,
    WHAT_HELPS_LABELS,
    EASY_SITUATION_EXAMPLES,
    HARD_SITUATION_EXAMPLES,
    WHAT_HELPS_EXAMPLES,
)

# Wizard is imported separately via CLI
__all__ = [
    "AttachmentStyle",
    "ConflictStyle",
    "BigFiveTrait",
    "PersonalityProfile",
    "SocialEnergy",
    "SituationRating",
    "WhatHelpsRating",
    "EmotionalProfile",
    "VirtualPerson",
    "DEFAULT_EASY_SITUATIONS",
    "DEFAULT_HARD_SITUATIONS",
    "DEFAULT_WHAT_HELPS",
    "EASY_SITUATION_LABELS",
    "HARD_SITUATION_LABELS",
    "WHAT_HELPS_LABELS",
    "EASY_SITUATION_EXAMPLES",
    "HARD_SITUATION_EXAMPLES",
    "WHAT_HELPS_EXAMPLES",
]