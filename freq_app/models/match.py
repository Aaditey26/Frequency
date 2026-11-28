"""Match model."""
from __future__ import annotations
import uuid
from datetime import datetime
from sqlalchemy import (
    ForeignKey, Index, UniqueConstraint, func, DateTime
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class Match(Base):
    """Mutual match between two users."""
    __tablename__ = "matches"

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
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    unmatched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user_a = relationship("User", back_populates="matches_as_user_a", foreign_keys=[user_a_id])
    user_b = relationship("User", back_populates="matches_as_user_b", foreign_keys=[user_b_id])

    __table_args__ = (
        UniqueConstraint("user_a_id", "user_b_id", name="uq_match_pair"),
        Index("ix_matches_user_a", "user_a_id"),
        Index("ix_matches_user_b", "user_b_id"),
    )

    @classmethod
    def canonical_order(cls, user1_id: uuid.UUID, user2_id: uuid.UUID) -> tuple[uuid.UUID, uuid.UUID]:
        """Return canonical ordering for a pair."""
        return (user1_id, user2_id) if user1_id < user2_id else (user2_id, user1_id)