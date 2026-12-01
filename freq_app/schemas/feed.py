"""Feed and swipe schemas."""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from freq_app.schemas.user import UserProfilePublic
from freq_app.schemas.profile import ProfileResponse


class FeedItem(BaseModel):
    """Single feed item with user and compatibility info."""
    user: UserProfilePublic
    profile: ProfileResponse
    taste_score: float
    simulation_score: Optional[float] = None
    simulation_ci_low: Optional[float] = None
    simulation_ci_high: Optional[float] = None
    is_provisional: bool = True
    # Reason for this profile appearing in feed
    match_reasons: List[str] = Field(default_factory=list)
    # Whether current user super liked this profile (show star badge)
    super_like: bool = False
    model_config = ConfigDict(from_attributes=True)


class FeedResponse(BaseModel):
    """Feed response with pagination."""
    items: List[FeedItem]
    next_cursor: Optional[str] = None
    has_more: bool = False
    total_count: int
    model_config = ConfigDict(from_attributes=True)


class SwipeRequest(BaseModel):
    """Swipe action request."""
    swiped_user_id: str
    direction: str = Field(..., pattern="^(left|right|super)$")
    model_config = ConfigDict(from_attributes=True)


class SwipeResponse(BaseModel):
    """Swipe action response."""
    swipe_id: str
    direction: str
    is_match: bool = False
    match_id: Optional[str] = None
    message: str
    model_config = ConfigDict(from_attributes=True)