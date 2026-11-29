"""Profile (taste) model."""
from __future__ import annotations
import uuid
import hashlib
import json
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy import (
    String, Text, DateTime, ForeignKey, Index, func, JSON
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import UUID
from freq_app.core.database import Base


class Profile(Base):
    """User's taste profile - 10 dimensions + basic info."""
    __tablename__ = "profiles"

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
    # Basic profile info
    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    bio: Mapped[str | None] = mapped_column(Text, nullable=True)
    # 10 taste dimensions as JSON (TasteDimension format: {"items": [...], "weights": {...}})
    music: Mapped[dict] = mapped_column(JSON, default=dict)
    movies: Mapped[dict] = mapped_column(JSON, default=dict)
    books: Mapped[dict] = mapped_column(JSON, default=dict)
    tv_shows: Mapped[dict] = mapped_column(JSON, default=dict)
    podcasts: Mapped[dict] = mapped_column(JSON, default=dict)
    games: Mapped[dict] = mapped_column(JSON, default=dict)
    food: Mapped[dict] = mapped_column(JSON, default=dict)
    travel: Mapped[dict] = mapped_column(JSON, default=dict)
    hobbies: Mapped[dict] = mapped_column(JSON, default=dict)
    values: Mapped[dict] = mapped_column(JSON, default=dict)

    # Version hash for cache invalidation
    input_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    # Relationship
    user = relationship("User", back_populates="profile")

    __table_args__ = (
        Index("ix_profiles_input_hash", "input_hash"),
    )

    def compute_input_hash(self) -> str:
        """Compute hash of taste data for cache invalidation."""
        TASTE_DIMENSIONS = [
            "music", "movies", "books", "tv_shows", "podcasts",
            "games", "food", "travel", "hobbies", "values"
        ]
        data = {}
        for dim in TASTE_DIMENSIONS:
            dim_data = getattr(self, dim)
            if dim_data:
                items = sorted(dim_data.get("items", []))
                weights = {k: dim_data.get("weights", {}).get(k, 3) for k in items}
                data[dim] = {"items": items, "weights": weights}
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:64]

    def to_frequency_dict(self) -> Dict[str, Any]:
        """Convert to dict compatible with frequency engine."""
        TASTE_DIMENSIONS = [
            "music", "movies", "books", "tv_shows", "podcasts",
            "games", "food", "travel", "hobbies", "values"
        ]
        result = {"user_id": str(self.user_id), "name": self.first_name or ""}
        for dim in TASTE_DIMENSIONS:
            dim_data = getattr(self, dim)
            if dim_data and dim_data.get("items"):
                items = dim_data.get("items", [])
                weights = dim_data.get("weights", {})
                affinity_dict = {}
                for item in items:
                    weight = weights.get(item, 3)
                    affinity = max(0.1, min(1.0, weight * 0.2))
                    affinity_dict[item] = affinity
                if affinity_dict:
                    result[dim] = affinity_dict
        return result