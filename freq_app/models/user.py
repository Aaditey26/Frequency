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
    # Quick start: display name / handle instead of email
    display_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    # Device secret hash for authentication (replaces password)
    device_secret_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    # Optional recovery code hash (one-time use)
    recovery_code_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    gender: Mapped[str] = mapped_column(String(50), nullable=False)
    age: Mapped[int] = mapped_column(nullable=False)  # Age for preferences, not DOB
    city: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Super like tracking (1 per day limit)
    super_like_count: Mapped[int] = mapped_column(default=0, nullable=False)
    last_super_like_date: Mapped[date | None] = mapped_column(Date, nullable=True)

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
    def first_name(self) -> str:
        """Alias for display_name for backward compatibility."""
        return self.display_name

    def is_adult(self) -> bool:
        """Check if user is 18+."""
        return self.age >= 18

    @property
    def onboarding_complete(self) -> bool:
        """Check if user has completed onboarding.

        Complete = profile (first_name) + tastes (at least 1 dimension with items)
        + emotional (created, even if empty) + preferences (created).
        """
        # Check profile exists with first_name
        if not self.profile or not self.profile.first_name:
            return False

        # Check at least one taste dimension has items
        taste_dims = [
            "music", "movies", "books", "tv_shows", "podcasts",
            "games", "food", "travel", "hobbies", "values"
        ]
        has_tastes = any(
            getattr(self.profile, dim, None) and getattr(self.profile, dim).get("items")
            for dim in taste_dims
        )
        if not has_tastes:
            return False

        # Check emotional profile exists
        if not self.emotional_profile:
            return False

        # Check preferences exist
        if not self.preferences:
            return False

        return True