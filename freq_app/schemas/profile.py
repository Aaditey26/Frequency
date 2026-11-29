"""Profile (taste) schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
import json


class TasteDimension(BaseModel):
    """A single taste dimension with items and weights."""
    category: Optional[str] = Field(None, description="Category name, e.g., 'music', 'movies' (inferred from field if not provided)")
    items: List[str] = Field(default_factory=list, description="Specific items user likes")
    weights: Dict[str, int] = Field(
        default_factory=dict,
        description="Item -> weight (1-5). Must match items length."
    )

    def to_frequency_dict(self) -> Dict[str, float]:
        """Convert to Frequency format: item -> affinity (0.1-1.0)."""
        result = {}
        for item in self.items:
            weight = self.weights.get(item, 3)
            # Map 1-5 to 0.1-1.0
            affinity = max(0.1, min(1.0, weight * 0.2))
            result[item] = affinity
        return result


class ProfileBase(BaseModel):
    """Base profile fields."""
    # Basic profile info
    first_name: Optional[str] = None
    bio: Optional[str] = None
    # 10 taste dimensions
    music: Optional[TasteDimension] = None
    movies: Optional[TasteDimension] = None
    books: Optional[TasteDimension] = None
    tv_shows: Optional[TasteDimension] = None
    podcasts: Optional[TasteDimension] = None
    games: Optional[TasteDimension] = None
    food: Optional[TasteDimension] = None
    travel: Optional[TasteDimension] = None
    hobbies: Optional[TasteDimension] = None
    values: Optional[TasteDimension] = None

    # Computed hash of all profile inputs for cache invalidation
    input_hash: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class ProfileCreate(ProfileBase):
    """Create profile request."""
    # user_id is inferred from auth token, not required in request
    user_id: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class ProfileUpdate(ProfileBase):
    """Update profile request (all optional)."""
    model_config = ConfigDict(from_attributes=True)


class ProfileResponse(ProfileBase):
    """Profile response with metadata."""
    id: str
    user_id: str
    first_name: Optional[str] = None
    bio: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ProfileWithScore(ProfileResponse):
    """Profile with compatibility score."""
    taste_score: float
    simulation_score: Optional[float] = None
    simulation_ci_low: Optional[float] = None
    simulation_ci_high: Optional[float] = None
    is_provisional: bool = True
    model_config = ConfigDict(from_attributes=True)