"""
Emotional Profile Models for Frequency.

Defines the EmotionalProfile attached to a user profile, VirtualPerson for simulation,
and supporting enums. No diagnoses anywhere - all fields are descriptive and optional.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AttachmentStyle(str, Enum):
    """Attachment style categories."""

    SECURE = "secure"
    ANXIOUS = "anxious"
    AVOIDANT = "avoidant"
    MIXED = "mixed"


class ConflictStyle(str, Enum):
    """Conflict resolution style categories."""

    TALK_IT_OUT = "talk_it_out"
    NEED_SPACE_FIRST = "need_space_first"
    AVOID = "avoid"
    ESCALATE = "escalate"


class BigFiveTrait(str, Enum):
    """Big Five personality traits."""

    OPENNESS = "openness"
    CONSCIENTIOUSNESS = "conscientiousness"
    EXTRAVERSION = "extraversion"
    AGREEABLENESS = "agreeableness"
    NEUROTICISM = "neuroticism"  # Low = emotionally stable


# Predefined easy/hard situations and what-helps items
DEFAULT_EASY_SITUATIONS = [
    "quiet_dinners",
    "planned_dates",
    "deep_talks",
    "outdoor_walks",
    "gaming_together",
    "cooking_together",
    "watching_movies",
    "listening_to_music",
    "reading_together",
    "morning_coffee",
]

DEFAULT_HARD_SITUATIONS = [
    "loud_crowds",
    "long_phone_calls",
    "surprise_plans",
    "meeting_new_people",
    "being_criticized",
    "sudden_schedule_changes",
    "unexpected_visitors",
    "public_speaking",
    "conflict_confrontation",
    "being_ignored",
]

DEFAULT_WHAT_HELPS = [
    "give_me_space",
    "check_in_gently",
    "plan_ahead",
    "reassure_me",
    "use_humor",
    "listen_without_fixing",
    "physical_affection",
    "verbal_affirmation",
    "distract_me",
    "stay_present",
]

EASY_SITUATION_LABELS = {
    "quiet_dinners": "Quiet dinners together",
    "planned_dates": "Planned dates (knowing what to expect)",
    "deep_talks": "Deep, meaningful conversations",
    "outdoor_walks": "Outdoor walks or nature time",
    "gaming_together": "Gaming or playing together",
    "cooking_together": "Cooking or baking together",
    "watching_movies": "Watching movies/shows together",
    "listening_to_music": "Listening to music together",
    "reading_together": "Reading in the same room",
    "morning_coffee": "Slow mornings with coffee",
}

HARD_SITUATION_LABELS = {
    "loud_crowds": "Loud crowds or parties",
    "long_phone_calls": "Long phone calls",
    "surprise_plans": "Surprise or last-minute plans",
    "meeting_new_people": "Meeting new people",
    "being_criticized": "Being criticized or corrected",
    "sudden_schedule_changes": "Sudden schedule changes",
    "unexpected_visitors": "Unexpected visitors",
    "public_speaking": "Public speaking or being the center of attention",
    "conflict_confrontation": "Direct conflict or confrontation",
    "being_ignored": "Being ignored or not responded to",
}

WHAT_HELPS_LABELS = {
    "give_me_space": "Give me space and time alone",
    "check_in_gently": "Check in gently without pressure",
    "plan_ahead": "Plan things ahead with me",
    "reassure_me": "Reassure me verbally",
    "use_humor": "Use humor to lighten the mood",
    "listen_without_fixing": "Listen without trying to fix it",
    "physical_affection": "Physical affection (hug, hand hold)",
    "verbal_affirmation": "Verbal affirmation and validation",
    "distract_me": "Distract me with something fun",
    "stay_present": "Stay present and don't withdraw",
}

EASY_SITUATION_EXAMPLES = {
    "quiet_dinners": "e.g., a calm dinner at home or quiet restaurant",
    "planned_dates": "e.g., 'Saturday 7pm: movie then dessert' — knowing the plan",
    "deep_talks": "e.g., talking about values, dreams, fears over tea",
    "outdoor_walks": "e.g., a park walk, hiking trail, or beach stroll",
    "gaming_together": "e.g., co-op games, board games, or video games side by side",
    "cooking_together": "e.g., making a meal together, trying a new recipe",
    "watching_movies": "e.g., movie night with snacks, picking a film together",
    "listening_to_music": "e.g., sharing playlists, discovering new artists together",
    "reading_together": "e.g., parallel reading in the same room, book club for two",
    "morning_coffee": "e.g., unrushed weekend mornings with coffee/tea",
}

HARD_SITUATION_EXAMPLES = {
    "loud_crowds": "e.g., packed bars, concerts, big parties, festivals",
    "long_phone_calls": "e.g., hour+ calls, especially unexpected ones",
    "surprise_plans": "e.g., 'Surprise! We're going to X right now!'",
    "meeting_new_people": "e.g., parties where you know no one, networking events",
    "being_criticized": "e.g., unsolicited feedback, being told you're wrong",
    "sudden_schedule_changes": "e.g., plans cancelled/moved at the last minute",
    "unexpected_visitors": "e.g., someone showing up unannounced",
    "public_speaking": "e.g., giving a toast, presenting, being put on the spot",
    "conflict_confrontation": "e.g., heated arguments, being confronted directly",
    "being_ignored": "e.g., messages left on read, silence after a question",
}

WHAT_HELPS_EXAMPLES = {
    "give_me_space": "e.g., 'I'll be in the other room, come find me when ready'",
    "check_in_gently": "e.g., 'Thinking of you, no need to reply' text",
    "plan_ahead": "e.g., sharing a calendar, deciding Friday's plan on Wednesday",
    "reassure_me": "e.g., 'You're doing great, I'm here with you'",
    "use_humor": "e.g., a silly meme, inside joke, playful teasing",
    "listen_without_fixing": "e.g., 'That sounds really hard. Want to say more?'",
    "physical_affection": "e.g., a long hug, holding hand, sitting close",
    "verbal_affirmation": "e.g., 'I appreciate you,' 'You matter to me'",
    "distract_me": "e.g., 'Want to watch something dumb and laugh?'",
    "stay_present": "e.g., staying in the room, not walking away mid-conversation",
}


class SituationRating(BaseModel):
    """A situation with its intensity rating (1-10)."""

    situation: str = Field(..., description="Situation key (e.g., 'quiet_dinners')")
    rating: int = Field(..., ge=1, le=10, description="Intensity rating 1-10")
    custom_label: str | None = Field(
        None, description="User's own words for this situation"
    )

    @property
    def label(self) -> str:
        """Get the human-readable label."""
        if self.custom_label:
            return self.custom_label
        return EASY_SITUATION_LABELS.get(
            self.situation, HARD_SITUATION_LABELS.get(self.situation, self.situation)
        )

    @property
    def example(self) -> str:
        """Get the example text."""
        return EASY_SITUATION_EXAMPLES.get(
            self.situation, HARD_SITUATION_EXAMPLES.get(self.situation, "")
        )


class WhatHelpsRating(BaseModel):
    """A 'what helps' item with its helpfulness rating (1-10)."""

    action: str = Field(..., description="Action key (e.g., 'give_me_space')")
    rating: int = Field(..., ge=1, le=10, description="How much this helps 1-10")

    @property
    def label(self) -> str:
        """Get the human-readable label."""
        return WHAT_HELPS_LABELS.get(self.action, self.action)

    @property
    def example(self) -> str:
        """Get the example text."""
        return WHAT_HELPS_EXAMPLES.get(self.action, "")


class SocialEnergy(BaseModel):
    """Social energy preferences."""

    model_config = ConfigDict(arbitrary_types_allowed=True, from_attributes=True)

    time_with_people_feels_good: int = Field(
        default=5, ge=1, le=10, description="How much time with people feels good (1-10)"
    )
    alone_time_needed: int = Field(
        default=5, ge=1, le=10, description="How much alone time is needed to recharge (1-10)"
    )
    meet_frequency: int = Field(
        default=5, ge=1, le=10, description="How often they like to meet people (1-10)"
    )


class PersonalityProfile(BaseModel):
    """Big Five personality scores (0-10 each) plus attachment and conflict styles."""

    model_config = ConfigDict(arbitrary_types_allowed=True, from_attributes=True)

    openness: int = Field(default=5, ge=0, le=10, description="Openness to experience (0-10)")
    conscientiousness: int = Field(default=5, ge=0, le=10, description="Conscientiousness (0-10)")
    extraversion: int = Field(default=5, ge=0, le=10, description="Extraversion (0-10)")
    agreeableness: int = Field(default=5, ge=0, le=10, description="Agreeableness (0-10)")
    neuroticism: int = Field(default=5, ge=0, le=10, description="Neuroticism / emotional sensitivity (0-10)")

    attachment_style: AttachmentStyle = Field(
        default=AttachmentStyle.SECURE, description="Attachment style"
    )
    conflict_style: ConflictStyle = Field(
        default=ConflictStyle.TALK_IT_OUT, description="Conflict resolution style"
    )

    def emotional_stability(self) -> float:
        """Return emotional stability (inverse of neuroticism), 0-1 scale."""
        return 1.0 - (self.neuroticism / 10.0)


class EmotionalProfile(BaseModel):
    """
    Complete emotional profile for a user.
    All fields optional; skipped fields use neutral defaults.
    """

    user_id: str
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # Personality
    personality: PersonalityProfile = Field(default_factory=PersonalityProfile)

    # Social energy
    social_energy: SocialEnergy = Field(default_factory=SocialEnergy)

    # Things I find easy (energy-giving)
    easy_situations: list[SituationRating] = Field(
        default_factory=list, description="Situations that give energy/comfort, rated 1-10"
    )

    # Things I find hard (draining)
    hard_situations: list[SituationRating] = Field(
        default_factory=list, description="Situations that drain/feel awkward, rated 1-10"
    )

    # What helps me
    what_helps: list[WhatHelpsRating] = Field(
        default_factory=list, description="What partner can do when things get hard, rated 1-10"
    )

    # Custom free-text notes
    notes: str | None = Field(None, description="Any additional notes in user's own words")

    def get_easy_rating(self, situation: str) -> int:
        """Get rating for an easy situation (default 5 if not set)."""
        for item in self.easy_situations:
            if item.situation == situation:
                return item.rating
        return 5  # neutral default

    def get_hard_rating(self, situation: str) -> int:
        """Get rating for a hard situation (default 5 if not set)."""
        for item in self.hard_situations:
            if item.situation == situation:
                return item.rating
        return 5  # neutral default

    def get_helps_rating(self, action: str) -> int:
        """Get rating for a what-helps action (default 5 if not set)."""
        for item in self.what_helps:
            if item.action == action:
                return item.rating
        return 5  # neutral default

    def add_easy(self, situation: str, rating: int, custom_label: str | None = None) -> None:
        """Add or update an easy situation."""
        rating = max(1, min(10, rating))
        for item in self.easy_situations:
            if item.situation == situation:
                item.rating = rating
                item.custom_label = custom_label
                self.updated_at = datetime.now()
                return
        self.easy_situations.append(SituationRating(situation=situation, rating=rating, custom_label=custom_label))
        self.updated_at = datetime.now()

    def add_hard(self, situation: str, rating: int, custom_label: str | None = None) -> None:
        """Add or update a hard situation."""
        rating = max(1, min(10, rating))
        for item in self.hard_situations:
            if item.situation == situation:
                item.rating = rating
                item.custom_label = custom_label
                self.updated_at = datetime.now()
                return
        self.hard_situations.append(SituationRating(situation=situation, rating=rating, custom_label=custom_label))
        self.updated_at = datetime.now()

    def add_helps(self, action: str, rating: int) -> None:
        """Add or update a what-helps action."""
        rating = max(1, min(10, rating))
        for item in self.what_helps:
            if item.action == action:
                item.rating = rating
                self.updated_at = datetime.now()
                return
        self.what_helps.append(WhatHelpsRating(action=action, rating=rating))
        self.updated_at = datetime.now()

    def remove_easy(self, situation: str) -> bool:
        """Remove an easy situation. Returns True if removed."""
        for i, item in enumerate(self.easy_situations):
            if item.situation == situation:
                self.easy_situations.pop(i)
                self.updated_at = datetime.now()
                return True
        return False

    def remove_hard(self, situation: str) -> bool:
        """Remove a hard situation. Returns True if removed."""
        for i, item in enumerate(self.hard_situations):
            if item.situation == situation:
                self.hard_situations.pop(i)
                self.updated_at = datetime.now()
                return True
        return False

    def remove_helps(self, action: str) -> bool:
        """Remove a what-helps action. Returns True if removed."""
        for i, item in enumerate(self.what_helps):
            if item.action == action:
                self.what_helps.pop(i)
                self.updated_at = datetime.now()
                return True
        return False

    def parse_pasted_list(self, text: str, category: Literal["easy", "hard", "helps"]) -> list[tuple[str, int]]:
        """Parse a pasted list like 'loud_crowds:8, long_calls:6' into (key, rating) tuples."""
        results = []
        for part in text.split(","):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                key, rating_str = part.rsplit(":", 1)
                key = key.strip()
                try:
                    rating = int(rating_str.strip())
                    rating = max(1, min(10, rating))
                except ValueError:
                    rating = 5
            else:
                key = part
                rating = 5
            results.append((key, rating))
        return results


class VirtualPerson(BaseModel):
    """
    A virtual person for simulation, built from unified profile (taste + emotional).
    Includes traits, tastes, easy/hard situations, what-helps, and mood state.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True, from_attributes=True)

    user_id: str
    display_name: str | None = None

    # Personality traits (from emotional profile)
    personality: PersonalityProfile

    # Social energy
    social_energy: SocialEnergy

    # Situations with intensities
    easy_situations: dict[str, int] = Field(default_factory=dict)  # situation -> rating 1-10
    hard_situations: dict[str, int] = Field(default_factory=dict)
    what_helps: dict[str, int] = Field(default_factory=dict)  # action -> rating 1-10

    # Taste profile reference (for shared interest computation)
    taste_profile_id: str | None = None

    # Mood state (mean-reverting process)
    mood: float = Field(default=0.0, ge=-1.0, le=1.0, description="Current mood -1 to 1")
    mood_mu: float = Field(default=0.0, description="Long-term mood baseline")
    mood_theta: float = Field(default=0.1, description="Speed of mean reversion")
    mood_sigma: float = Field(default=0.15, description="Noise volatility")

    # Relationship state toward partner
    liking: float = Field(default=0.0, ge=-1.0, le=1.0, description="Liking toward partner -1 to 1")
    comfort: float = Field(default=0.0, ge=-1.0, le=1.0, description="Comfort with partner -1 to 1")
    unresolved_conflicts: int = Field(default=0, ge=0, description="Count of unresolved conflicts")

    @classmethod
    def from_profiles(cls, taste_profile: "UserProfile", emotional_profile: EmotionalProfile) -> "VirtualPerson":
        """Create VirtualPerson from unified taste and emotional profiles."""
        from frequency.models import UserProfile

        # Determine mood parameters from personality
        emotional_stability = emotional_profile.personality.emotional_stability()
        agreeableness = emotional_profile.personality.agreeableness / 10.0

        # Low emotional stability = larger sigma (more volatile), slower recovery (lower theta)
        mood_sigma = 0.1 + (1.0 - emotional_stability) * 0.3  # 0.1 to 0.4
        mood_theta = 0.05 + emotional_stability * 0.2  # 0.05 to 0.25
        mood_mu = (agreeableness - 0.5) * 0.3  # -0.15 to 0.15 baseline

        return cls(
            user_id=emotional_profile.user_id,
            display_name=taste_profile.display_name,
            personality=emotional_profile.personality,
            social_energy=emotional_profile.social_energy,
            easy_situations={item.situation: item.rating for item in emotional_profile.easy_situations},
            hard_situations={item.situation: item.rating for item in emotional_profile.hard_situations},
            what_helps={item.action: item.rating for item in emotional_profile.what_helps},
            taste_profile_id=taste_profile.user_id,
            mood_mu=mood_mu,
            mood_theta=mood_theta,
            mood_sigma=mood_sigma,
        )

    def mood_step(self, event_push: float = 0.0, noise: float | None = None) -> float:
        """
        Update mood: m[t+1] = m[t] + theta*(mu - m[t]) + sigma*noise + event_push
        Returns new mood value.
        """
        import random

        if noise is None:
            noise = random.gauss(0, 1)

        # Mean-reverting Ornstein-Uhlenbeck step
        self.mood = self.mood + self.mood_theta * (self.mood_mu - self.mood) + self.mood_sigma * noise + event_push

        # Clamp to [-1, 1]
        self.mood = max(-1.0, min(1.0, self.mood))
        return self.mood

    def event_push_from_situation(
        self, situation: str, is_easy: bool, partner_response: str | None = None
    ) -> float:
        """
        Calculate mood push from a situation.
        - Easy situations: positive push proportional to intensity
        - Hard situations: negative push proportional to intensity
        - If partner responds with matching 'what helps', reduce negative push
        """
        if is_easy:
            intensity = self.easy_situations.get(situation, 5)
            # Positive push: 0.02 to 0.2 based on intensity 1-10
            base_push = intensity * 0.02
        else:
            intensity = self.hard_situations.get(situation, 5)
            # Negative push: -0.02 to -0.2 based on intensity 1-10
            base_push = -intensity * 0.02

            # Check if partner response matches what helps
            if partner_response and partner_response in self.what_helps:
                helps_rating = self.what_helps[partner_response]
                # Reduce negative push by up to 80% based on how much it helps (1-10)
                reduction = helps_rating / 10.0 * 0.8
                base_push = base_push * (1.0 - reduction)

        return base_push

    def update_liking_comfort(self, interaction_quality: float, was_hard: bool, partner_helped: bool) -> None:
        """
        Update liking and comfort after an interaction.
        interaction_quality: -1 to 1 (negative = bad, positive = good)
        was_hard: whether a hard situation was triggered
        partner_helped: whether partner responded with what helps
        """
        # Liking updates from interaction quality
        self.liking += interaction_quality * 0.1
        self.liking = max(-1.0, min(1.0, self.liking))

        # Comfort changes ONLY from events - no built-in drift
        # Hard situation without help: comfort drops
        # Hard situation with help: small comfort gain from being supported
        # Easy situation (positive interaction_quality): comfort increases slightly
        # Neutral (no situation, interaction_quality <= 0): no change
        if was_hard and not partner_helped:
            self.comfort -= 0.05
        elif was_hard and partner_helped:
            self.comfort += 0.02  # Comfort gain from being supported
        elif interaction_quality > 0:
            self.comfort += 0.005  # Easy situations only (reduced from 0.01)
        # If interaction_quality <= 0 and no hard situation: no comfort change

        self.comfort = max(-1.0, min(1.0, self.comfort))

    def satisfaction(self) -> float:
        """Overall relationship satisfaction (0-1 scale)."""
        # Combine liking, comfort, mood, and inverse conflicts
        base = (self.liking + 1) / 2 * 0.4 + (self.comfort + 1) / 2 * 0.4 + (self.mood + 1) / 2 * 0.1
        conflict_penalty = min(0.1 * self.unresolved_conflicts, 0.5)
        return max(0.0, min(1.0, base - conflict_penalty))

    def wants_to_continue(self) -> bool:
        """Whether this person wants to continue the relationship."""
        return self.satisfaction() > 0.3 and self.liking > -0.3


# Import UserProfile for type hints
from frequency.models import UserProfile  # noqa: E402