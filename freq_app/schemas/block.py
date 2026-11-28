"""Block schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from freq_app.schemas.user import UserProfilePublic


class BlockRequest(BaseModel):
    """Block user request."""
    blocked_user_id: str
    reason: Optional[str] = Field(None, max_length=500)
    model_config = ConfigDict(from_attributes=True)


class BlockResponse(BaseModel):
    """Block response."""
    block_id: str
    blocked_user: UserProfilePublic
    reason: Optional[str] = None
    created_at: datetime
    message: str = "User blocked successfully"
    model_config = ConfigDict(from_attributes=True)


class BlockListResponse(BaseModel):
    """List of blocked users."""
    blocks: List[BlockResponse]
    total_count: int
    model_config = ConfigDict(from_attributes=True)


class UnblockRequest(BaseModel):
    """Unblock user request."""
    blocked_user_id: str
    model_config = ConfigDict(from_attributes=True)


class UnblockResponse(BaseModel):
    """Unblock response."""
    message: str = "User unblocked successfully"
    model_config = ConfigDict(from_attributes=True)