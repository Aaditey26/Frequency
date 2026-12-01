"""User schemas for quick start prototype."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class UserBase(BaseModel):
    """Base user fields."""
    display_name: str = Field(..., min_length=1, max_length=50)
    age: int = Field(..., ge=18, le=120)
    city: Optional[str] = Field(None, max_length=100)
    gender: str = Field(..., max_length=50)
    model_config = ConfigDict(from_attributes=True)


class UserCreate(UserBase):
    """Fields required to create a user."""
    device_secret_hash: str
    recovery_code_hash: Optional[str] = None
    is_active: bool = True
    model_config = ConfigDict(from_attributes=True)


class UserUpdate(BaseModel):
    """Fields that can be updated."""
    display_name: Optional[str] = Field(None, min_length=1, max_length=50)
    city: Optional[str] = Field(None, max_length=100)
    gender: Optional[str] = Field(None, max_length=50)
    is_active: Optional[bool] = None
    model_config = ConfigDict(from_attributes=True)


class UserResponse(UserBase):
    """User response (safe fields only)."""
    id: str
    is_verified: bool
    is_active: bool
    created_at: datetime
    onboarding_complete: bool = False
    model_config = ConfigDict(from_attributes=True)


class UserProfilePublic(BaseModel):
    """Public user profile for feed display."""
    id: str
    display_name: str
    age: int
    city: str
    gender: str
    model_config = ConfigDict(from_attributes=True)