"""Authentication schemas for quick start prototype."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class QuickStartRequest(BaseModel):
    """Request to create a new account via quick start."""
    display_name: str = Field(..., min_length=1, max_length=50, description="Display name / handle")
    gender: str = Field(..., description="Gender identity", max_length=50)
    age: int = Field(..., ge=18, le=120, description="Age (must be 18+)")
    city: Optional[str] = Field(None, max_length=100, description="City (optional)")
    invite_code: str = Field(..., description="Invite code")
    confirmed_adult: bool = Field(..., description="Confirm user is 18+")
    model_config = ConfigDict(from_attributes=True)


class QuickStartResponse(BaseModel):
    """Response after successful quick start signup."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    refresh_token: str
    user_id: str
    display_name: str
    # Device secret returned ONCE - user must save it (e.g., in password manager)
    device_secret: str
    # Optional recovery code - shown once for account recovery
    recovery_code: Optional[str] = None
    message: str = "Account created! Save your device secret and recovery code."
    model_config = ConfigDict(from_attributes=True)


class DeviceSecretAuthRequest(BaseModel):
    """Request to authenticate with device secret."""
    device_secret: str
    model_config = ConfigDict(from_attributes=True)


class DeviceSecretAuthResponse(BaseModel):
    """Response after successful device secret authentication."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    refresh_token: str
    user_id: str
    display_name: str
    model_config = ConfigDict(from_attributes=True)


class RecoveryRequest(BaseModel):
    """Request to recover account using recovery code."""
    display_name: str = Field(..., min_length=1, max_length=50)
    recovery_code: str
    model_config = ConfigDict(from_attributes=True)


class RecoveryResponse(BaseModel):
    """Response after successful recovery."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    refresh_token: str
    user_id: str
    display_name: str
    device_secret: str
    recovery_code: Optional[str] = None
    message: str = "Account recovered! Save your new device secret and recovery code."
    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """Generic token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    """Request to refresh access token."""
    refresh_token: str
    model_config = ConfigDict(from_attributes=True)