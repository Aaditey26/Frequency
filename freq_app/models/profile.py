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
    """User's taste profile - 10 dimensions."""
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
    # Taste data as JSON
    music_artists: Mapped[list] = mapped_column(JSON, default=list)
    albums: Mapped[list] = mapped_column(JSON, default=list)
    album_depth: Mapped[float] = mapped_column(default=0.5)
    movie_genres: Mapped[list] = mapped_column(JSON, default=list)
    movie_directors: Mapped[list] = mapped_column(JSON, default=list)
    movie_studios: Mapped[list] = mapped_column(JSON, default=list)
    ott_platforms: Mapped[list] = mapped_column(JSON, default=list)
    weekly_watch_hours: Mapped[float] = mapped_column(default=0.0)
    tv_genres: Mapped[list] = mapped_column(JSON, default=list)
    tv_universes: Mapped[list] = mapped_column(JSON, default=list)
    tv_pace: Mapped[str] = mapped_column(String(20), default="either")
    hobbies: Mapped[list] = mapped_column(JSON, default=list)
    sports_played: Mapped[list] = mapped_column(JSON, default=list)
    sports_followed: Mapped[list] = mapped_column(JSON, default=list)
    rival_teams: Mapped[list] = mapped_column(JSON, default=list)
    gaming_hardware: Mapped[list] = mapped_column(JSON, default=list)
    gaming_focus: Mapped[float] = mapped_column(default=0.5)
    multiplayer_games: Mapped[list] = mapped_column(JSON, default=list)
    active_hours: Mapped[list] = mapped_column(JSON, default=list)
    board_games: Mapped[list] = mapped_column(JSON, default=list)
    board_complexity: Mapped[float] = mapped_column(default=3.0)
    photos: Mapped[list] = mapped_column(JSON, default=list)
    short_bio: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Weights (1-5) for each category
    weights: Mapped[dict] = mapped_column(JSON, default=dict)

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
        """Compute hash of taste data + weights for cache invalidation."""
        data = {
            "music_artists": sorted(self.music_artists),
            "albums": sorted(self.albums),
            "album_depth": self.album_depth,
            "movie_genres": sorted(self.movie_genres),
            "movie_directors": sorted(self.movie_directors),
            "movie_studios": sorted(self.movie_studios),
            "ott_platforms": sorted(self.ott_platforms),
            "weekly_watch_hours": self.weekly_watch_hours,
            "tv_genres": sorted(self.tv_genres),
            "tv_universes": sorted(self.tv_universes),
            "tv_pace": self.tv_pace,
            "hobbies": sorted(self.hobbies),
            "sports_played": sorted(self.sports_played),
            "sports_followed": sorted(self.sports_followed),
            "rival_teams": sorted(self.rival_teams),
            "gaming_hardware": sorted(self.gaming_hardware),
            "gaming_focus": self.gaming_focus,
            "multiplayer_games": sorted(self.multiplayer_games),
            "active_hours": sorted(self.active_hours),
            "board_games": sorted(self.board_games),
            "board_complexity": self.board_complexity,
            "weights": dict(sorted(self.weights.items())),
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]

    def to_frequency_dict(self) -> Dict[str, Any]:
        """Convert to dict compatible with frequency engine."""
        return {
            "user_id": str(self.user_id),
            "name": "",
            "music_artists": self.music_artists,
            "albums": self.albums,
            "album_depth": self.album_depth,
            "movie_genres": self.movie_genres,
            "movie_directors": self.movie_directors,
            "movie_studios": self.movie_studios,
            "ott_platforms": self.ott_platforms,
            "weekly_watch_hours": self.weekly_watch_hours,
            "tv_genres": self.tv_genres,
            "tv_universes": self.tv_universes,
            "tv_pace": self.tv_pace,
            "hobbies": self.hobbies,
            "sports_played": self.sports_played,
            "sports_followed": self.sports_followed,
            "rival_teams": self.rival_teams,
            "gaming_hardware": self.gaming_hardware,
            "gaming_focus": self.gaming_focus,
            "multiplayer_games": self.multiplayer_games,
            "active_hours": self.active_hours,
            "board_games": self.board_games,
            "board_complexity": self.board_complexity,
        }