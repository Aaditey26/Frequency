"""Block model."""
from __future__ import annotations
import uuid
from datetime import datetime
from sqlalchemy import (
    ForeignKey, Index, UniqueConstraint, func, DateTime, String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class Block(Base):
    """User blocks another user."""
    __tablename__ = "blocks"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    blocker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    blocked_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    blocker = relationship("User", back_populates="blocks_sent", foreign_keys=[blocker_id])
    blocked = relationship("User", back_populates="blocks_received", foreign_keys=[blocked_id])

    __table_args__ = (
        UniqueConstraint("blocker_id", "blocked_id", name="uq_block_pair"),
        Index("ix_blocks_blocker", "blocker_id"),
        Index("ix_blocks_blocked", "blocked_id"),
    )