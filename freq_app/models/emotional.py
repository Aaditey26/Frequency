"""Emotional profile model."""
from __future__ import annotations
import uuid
import hashlib
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    String, Text, DateTime, ForeignKey, Index, func, JSON, Integer
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class EmotionalProfile(Base):
    """User's emotional profile - private, never shared with other users."""
    __tablename__ = "emotional_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    # Personality (Big Five + attachment + conflict style)
    # 0-10 scale
    openness: Mapped[int] = mapped_column(Integer, default=5)
    conscientiousness: Mapped[int] = mapped_column(Integer, default=5)
    extraversion: Mapped[int] = mapped_column(Integer, default=5)
    agreeableness: Mapped[int] = mapped_column(Integer, default=5)
    neuroticism: Mapped[int] = mapped_column(Integer, default=5)
    attachment_style: Mapped[str] = mapped_column(String(20), default="secure")
    conflict_style: Mapped[str] = mapped_column(String(20), default="talk_it_out")

    # Social energy (1-10)
    time_with_people_feels_good: Mapped[int] = mapped_column(Integer, default=5)
    alone_time_needed: Mapped[int] = mapped_column(Integer, default=5)
    meet_frequency: Mapped[int] = mapped_column(Integer, default=5)

    # Easy situations (energy-giving) - list of {situation: str, rating: int}
    easy_situations: Mapped[list] = mapped_column(JSON, default=list)

    # Hard situations (draining) - PRIVATE, never exposed to others
    hard_situations: Mapped[list] = mapped_column(JSON, default=list)

    # What helps - PRIVATE, only complementary patterns shared
    what_helps: Mapped[list] = mapped_column(JSON, default=list)

    # Version hash for cache invalidation
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationship
    user = relationship("User", back_populates="emotional_profile")

    __table_args__ = (
        Index("ix_emotional_profiles_input_hash", "input_hash"),
    )

    def compute_input_hash(self) -> str:
        """Compute hash of emotional data for cache invalidation."""
        data = {
            "openness": self.openness,
            "conscientiousness": self.conscientiousness,
            "extraversion": self.extraversion,
            "agreeableness": self.agreeableness,
            "neuroticism": self.neuroticism,
            "attachment_style": self.attachment_style,
            "conflict_style": self.conflict_style,
            "time_with_people_feels_good": self.time_with_people_feels_good,
            "alone_time_needed": self.alone_time_needed,
            "meet_frequency": self.meet_frequency,
            "easy_situations": sorted(
                [f"{e['situation']}:{e['rating']}" for e in self.easy_situations]
            ),
            "hard_situations": sorted(
                [f"{h['situation']}:{h['rating']}" for h in self.hard_situations]
            ),
            "what_helps": sorted(
                [f"{w['action']}:{w['rating']}" for w in self.what_helps]
            ),
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]

    def to_frequency_dict(self) -> Dict[str, Any]:
        """Convert to dict compatible with frequency engine."""
        return {
            "personality": {
                "openness": self.openness,
                "conscientiousness": self.conscientiousness,
                "extraversion": self.extraversion,
                "agreeableness": self.agreeableness,
                "neuroticism": self.neuroticism,
                "attachment_style": self.attachment_style,
                "conflict_style": self.conflict_style,
            },
            "social_energy": {
                "time_with_people_feels_good": self.time_with_people_feels_good,
                "alone_time_needed": self.alone_time_needed,
                "meet_frequency": self.meet_frequency,
            },
            "easy_situations": self.easy_situations,
            "hard_situations": self.hard_situations,
            "what_helps": self.what_helps,
        }