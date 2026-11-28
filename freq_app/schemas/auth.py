"""Authentication schemas."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


class SignupRequest(BaseModel):
    """Request to create a new account."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    first_name: str = Field(..., min_length=1, max_length=50)
    date_of_birth: str  # ISO format date string, validated in service
    city: str = Field(..., min_length=1, max_length=100)
    gender: str = Field(..., description="Gender identity", max_length=50)
    model_config = ConfigDict(from_attributes=True)


class SignupResponse(BaseModel):
    """Response after successful signup."""
    user_id: str
    email: EmailStr
    first_name: str
    message: str = "Account created successfully. Please check your email to verify."
    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    """Request to log in with email and password."""
    email: EmailStr
    password: str
    model_config = ConfigDict(from_attributes=True)


class LoginResponse(BaseModel):
    """Response after successful login."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    user_id: str
    first_name: str
    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """Generic token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    model_config = ConfigDict(from_attributes=True)


class MagicLinkRequest(BaseModel):
    """Request a magic login link via email."""
    email: EmailStr
    model_config = ConfigDict(from_attributes=True)


class MagicLinkResponse(BaseModel):
    """Response to magic link request."""
    message: str = "If an account exists for this email, a magic link has been sent."
    model_config = ConfigDict(from_attributes=True)


class RefreshTokenRequest(BaseModel):
    """Request to refresh access token."""
    refresh_token: str
    model_config = ConfigDict(from_attributes=True)