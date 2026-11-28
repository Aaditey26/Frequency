"""User model."""
from __future__ import annotations
import uuid
from datetime import datetime, date
# from typing import Optional
from sqlalchemy import (
    String, DateTime, Date, Boolean, ForeignKey, Index, UniqueConstraint,
    func, select
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class User(Base):
    """User account."""
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    gender: Mapped[str] = mapped_column(String(50), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    profile = relationship(
        "Profile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    emotional_profile = relationship(
        "EmotionalProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    preferences = relationship(
        "Preference", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    swipes_sent = relationship(
        "Swipe", back_populates="swiper", foreign_keys="Swipe.swiper_id"
    )
    swipes_received = relationship(
        "Swipe", back_populates="swiped", foreign_keys="Swipe.swiped_id"
    )
    matches_as_user_a = relationship(
        "Match", back_populates="user_a", foreign_keys="Match.user_a_id"
    )
    matches_as_user_b = relationship(
        "Match", back_populates="user_b", foreign_keys="Match.user_b_id"
    )
    blocks_sent = relationship(
        "Block", back_populates="blocker", foreign_keys="Block.blocker_id"
    )
    blocks_received = relationship(
        "Block", back_populates="blocked", foreign_keys="Block.blocked_id"
    )
    reports_sent = relationship(
        "Report", back_populates="reporter", foreign_keys="Report.reporter_id"
    )
    reports_received = relationship(
        "Report", back_populates="reported", foreign_keys="Report.reported_id"
    )

    __table_args__ = (
        Index("ix_users_city_active", "city", "is_active"),
    )

    @property
    def age(self) -> int:
        """Calculate age from date of birth."""
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    def is_adult(self) -> bool:
        """Check if user is 18+."""
        return self.age >= 18