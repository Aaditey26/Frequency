"""Report schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict
from freq_app.schemas.user import UserProfilePublic


class ReportReason(str):
    """Report reason enum."""
    HARASSMENT = "harassment"
    SPAM = "spam"
    FAKE_PROFILE = "fake_profile"
    INAPPROPRIATE_CONTENT = "inappropriate_content"
    SCAM = "scam"
    OTHER = "other"


class ReportRequest(BaseModel):
    """Report user request."""
    reported_user_id: str
    reason: str = Field(..., pattern="^(harassment|spam|fake_profile|inappropriate_content|scam|other)$")
    description: Optional[str] = Field(None, max_length=2000)
    model_config = ConfigDict(from_attributes=True)


class ReportResponse(BaseModel):
    """Report response."""
    report_id: str
    reported_user: UserProfilePublic
    reason: str
    description: Optional[str] = None
    status: str = "pending"
    created_at: datetime
    message: str = "Report submitted successfully. Our team will review it."
    model_config = ConfigDict(from_attributes=True)


class ReportListResponse(BaseModel):
    """List of reports (admin only)."""
    reports: List[ReportResponse]
    total_count: int
    model_config = ConfigDict(from_attributes=True)