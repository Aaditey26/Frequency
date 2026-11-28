"""Report model."""
from __future__ import annotations
import uuid
from datetime import datetime
from sqlalchemy import (
    ForeignKey, Index, String, func, DateTime
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class Report(Base):
    """User report on another user."""
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    reporter_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    reported_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    reason: Mapped[str] = mapped_column(String(50), nullable=False)  # harassment, spam, fake_profile, etc.
    description: Mapped[str] = mapped_column(String(2000), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)  # pending, reviewed, dismissed, action_taken
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reviewed_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Relationships
    reporter = relationship("User", back_populates="reports_sent", foreign_keys=[reporter_id])
    reported = relationship("User", back_populates="reports_received", foreign_keys=[reported_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])

    __table_args__ = (
        Index("ix_reports_reporter", "reporter_id"),
        Index("ix_reports_reported", "reported_id"),
        Index("ix_reports_status", "status"),
    )