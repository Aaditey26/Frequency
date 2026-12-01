"""Swipe model."""
from __future__ import annotations
import uuid
from datetime import datetime
from sqlalchemy import (
    String, ForeignKey, Index, UniqueConstraint, func, DateTime
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class SwipeDirection(str):
    """Swipe direction enum."""
    LEFT = "left"
    RIGHT = "right"
    SUPER = "super"


class Swipe(Base):
    """User swipe on another user."""
    __tablename__ = "swipes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    swiper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    swiped_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # left, right
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    swiper = relationship("User", back_populates="swipes_sent", foreign_keys=[swiper_id])
    swiped = relationship("User", back_populates="swipes_received", foreign_keys=[swiped_id])

    __table_args__ = (
        # A user can only swipe on another user once (idempotent)
        UniqueConstraint("swiper_id", "swiped_id", name="uq_swiper_swiped"),
        # Cannot swipe on self
        # Index for feed queries
        Index("ix_swipes_swiper_created", "swiper_id", "created_at"),
        Index("ix_swipes_swiped_direction", "swiped_id", "direction"),
    )