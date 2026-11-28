"""Preference model."""
from __future__ import annotations
import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    String, Integer, ForeignKey, JSON, func, DateTime
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class Preference(Base):
    """User's matching preferences."""
    __tablename__ = "preferences"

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

    # Age range
    min_age: Mapped[int] = mapped_column(Integer, default=18)
    max_age: Mapped[int] = mapped_column(Integer, default=99)

    # Who they want to see
    # "men", "women", "nonbinary", "everyone"
    genders_of_interest: Mapped[list] = mapped_column(JSON, default=lambda: ["everyone"])

    # Coarse location - city only
    cities_of_interest: Mapped[list] = mapped_column(JSON, default=list)  # empty = all cities

    # Maximum distance in km (optional, for future use)
    max_distance_km: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationship
    user = relationship("User", back_populates="preferences")