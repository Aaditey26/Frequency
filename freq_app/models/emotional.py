"""Emotional profile model."""
from __future__ import annotations
import uuid
import hashlib
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    String, Text, DateTime, ForeignKey, Index, func, JSON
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

    # Big Five personality traits (0.0-1.0) as JSON
    big_five: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Attachment style scores (0.0-1.0) as JSON
    attachment: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Conflict resolution style (0.0-1.0) as JSON
    conflict_style: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Social energy profile (0.0-1.0) as JSON
    social_energy: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # Easy situations (energy-giving) - list of strings
    easy_situations: Mapped[Optional[List[str]]] = mapped_column(JSON, default=list)

    # Hard situations (draining) - list of {situation: str, trait_rating: int, what_helps: str}
    hard_situations: Mapped[Optional[List[dict]]] = mapped_column(JSON, default=list)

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
        canonical = {}

        # Big Five
        if self.big_five:
            bf = self.big_five
            canonical["big_five"] = {
                "openness": round(bf.get("openness", 0), 3),
                "conscientiousness": round(bf.get("conscientiousness", 0), 3),
                "extraversion": round(bf.get("extraversion", 0), 3),
                "agreeableness": round(bf.get("agreeableness", 0), 3),
                "neuroticism": round(bf.get("neuroticism", 0), 3),
            }

        # Attachment
        if self.attachment:
            att = self.attachment
            canonical["attachment"] = {
                "secure": round(att.get("secure", 0), 3),
                "anxious": round(att.get("anxious", 0), 3),
                "avoidant": round(att.get("avoidant", 0), 3),
                "disorganized": round(att.get("disorganized", 0), 3),
            }

        # Conflict style
        if self.conflict_style:
            cs = self.conflict_style
            canonical["conflict_style"] = {
                "pursue": round(cs.get("pursue", 0), 3),
                "withdraw": round(cs.get("withdraw", 0), 3),
                "escalate": round(cs.get("escalate", 0), 3),
                "need_space_first": round(cs.get("need_space_first", 0), 3),
                "check_in_gently": round(cs.get("check_in_gently", 0), 3),
            }

        # Social energy
        if self.social_energy:
            se = self.social_energy
            canonical["social_energy"] = {
                "recharges_alone": round(se.get("recharges_alone", 0), 3),
                "recharges_with_others": round(se.get("recharges_with_others", 0), 3),
                "group_comfort": round(se.get("group_comfort", 0), 3),
                "one_on_one_preference": round(se.get("one_on_one_preference", 0), 3),
            }

        # Easy situations (sorted)
        if self.easy_situations:
            canonical["easy_situations"] = sorted(self.easy_situations)

        # Hard situations (sorted by situation text)
        if self.hard_situations:
            canonical["hard_situations"] = sorted(
                [
                    {
                        "situation": h.get("situation", ""),
                        "trait_rating": h.get("trait_rating", 3),
                        "what_helps": h.get("what_helps", ""),
                    }
                    for h in self.hard_situations
                ],
                key=lambda x: x["situation"]
            )

        json_str = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(json_str.encode()).hexdigest()[:64]

    def to_frequency_dict(self) -> Dict[str, Any]:
        """Convert to dict compatible with frequency engine.

        This is used ONLY for the simulation, never exposed to other users.
        """
        result = {}

        if self.big_five:
            bf = self.big_five
            result["personality"] = {
                "openness": bf.get("openness", 0.5),
                "conscientiousness": bf.get("conscientiousness", 0.5),
                "extraversion": bf.get("extraversion", 0.5),
                "agreeableness": bf.get("agreeableness", 0.5),
                "neuroticism": bf.get("neuroticism", 0.5),
            }

        if self.attachment:
            att = self.attachment
            result["attachment"] = {
                "secure": att.get("secure", 0.5),
                "anxious": att.get("anxious", 0.2),
                "avoidant": att.get("avoidant", 0.2),
                "disorganized": att.get("disorganized", 0.1),
            }

        if self.conflict_style:
            cs = self.conflict_style
            result["conflict_style"] = {
                "pursue": cs.get("pursue", 0.3),
                "withdraw": cs.get("withdraw", 0.3),
                "escalate": cs.get("escalate", 0.2),
                "need_space_first": cs.get("need_space_first", 0.3),
                "check_in_gently": cs.get("check_in_gently", 0.3),
            }

        if self.social_energy:
            se = self.social_energy
            result["social_energy"] = {
                "recharges_alone": se.get("recharges_alone", 0.5),
                "recharges_with_others": se.get("recharges_with_others", 0.5),
                "group_comfort": se.get("group_comfort", 0.5),
                "one_on_one_preference": se.get("one_on_one_preference", 0.5),
            }

        # Easy situations
        if self.easy_situations:
            result["easy_situations"] = self.easy_situations

        # Hard situations with trait ratings and what helps
        if self.hard_situations:
            result["hard_situations"] = self.hard_situations

        return result