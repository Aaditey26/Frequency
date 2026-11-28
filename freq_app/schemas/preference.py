"""Preference schemas."""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict


class PreferenceBase(BaseModel):
    """Base preference fields."""
    min_age: int = Field(18, ge=18, le=99)
    max_age: int = Field(99, ge=18, le=99)
    genders_of_interest: List[str] = Field(
        default_factory=lambda: ["everyone"],
        description="Options: men, women, nonbinary, everyone"
    )
    cities_of_interest: List[str] = Field(
        default_factory=list,
        description="Empty = all cities"
    )
    max_distance_km: Optional[int] = Field(None, ge=1, le=5000)
    model_config = ConfigDict(from_attributes=True)


from uuid import UUID


class PreferenceCreate(PreferenceBase):
    """Create preferences request."""
    # user_id is inferred from auth token, not required in request
    user_id: Optional[UUID] = None
    model_config = ConfigDict(from_attributes=True)


class PreferenceUpdate(PreferenceBase):
    """Update preferences request (all optional)."""
    min_age: Optional[int] = Field(None, ge=18, le=99)
    max_age: Optional[int] = Field(None, ge=18, le=99)
    model_config = ConfigDict(from_attributes=True)


class PreferenceResponse(PreferenceBase):
    """Preferences response."""
    id: UUID
    user_id: UUID
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)