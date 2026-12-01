"""Pair score model - cached compatibility scores between users."""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    ForeignKey, Index, UniqueConstraint, func, DateTime, Float, Integer, String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class PairScore(Base):
    """Cached compatibility score for a user pair."""
    __tablename__ = "pair_scores"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    # Canonical ordering: user_a_id < user_b_id
    user_a_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_b_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Profile input hashes when this score was computed
    profile_a_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    profile_b_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    emotional_a_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    emotional_b_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    # Stage 1: Taste-only score (0-100)
    taste_score: Mapped[float] = mapped_column(Float, nullable=False)

    # Stage 2: Full simulation score (0-100) with confidence interval
    simulation_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    simulation_ci_low: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    simulation_ci_high: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    simulation_runs: Mapped[int] = mapped_column(Integer, default=0)
    simulation_seed: Mapped[int] = mapped_column(Integer, default=42)

    # Metadata
    is_provisional: Mapped[bool] = mapped_column(default=True, nullable=False)  # True = taste only
    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("user_a_id", "user_b_id", name="uq_pair_score"),
        Index("ix_pair_scores_user_a", "user_a_id"),
        Index("ix_pair_scores_user_b", "user_b_id"),
        Index("ix_pair_scores_score", "simulation_score"),
    )

    @classmethod
    def canonical_order(cls, user1_id: uuid.UUID, user2_id: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
        """Return canonical ordering for a pair."""
        return (user1_id, user2_id) if user1_id < user2_id else (user2_id, user1_id)

    @property
    def display_score(self) -> float:
        """Return the best available score for display."""
        # If we have a meaningful simulation score (> 0), use it
        # Otherwise fall back to taste score
        if self.simulation_score is not None and self.simulation_score > 0:
            return self.simulation_score
        return self.taste_score