"""Match schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from freq_app.schemas.user import UserProfilePublic
from freq_app.schemas.profile import ProfileWithScore


class MatchResponse(BaseModel):
    """Match response with full profile info."""
    match_id: str
    user: UserProfilePublic
    profile: ProfileWithScore
    matched_at: datetime
    model_config = ConfigDict(from_attributes=True)


class MatchListResponse(BaseModel):
    """List of matches."""
    matches: List[MatchResponse]
    total_count: int
    model_config = ConfigDict(from_attributes=True)


class UnmatchRequest(BaseModel):
    """Request to unmatch."""
    match_id: str
    model_config = ConfigDict(from_attributes=True)


class UnmatchResponse(BaseModel):
    """Unmatch response."""
    message: str = "Successfully unmatched"
    model_config = ConfigDict(from_attributes=True)