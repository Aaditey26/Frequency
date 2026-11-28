"""Emotional profile schemas."""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class BigFive(BaseModel):
    """Big Five personality traits (0.0-1.0)."""
    openness: float = Field(..., ge=0.0, le=1.0)
    conscientiousness: float = Field(..., ge=0.0, le=1.0)
    extraversion: float = Field(..., ge=0.0, le=1.0)
    agreeableness: float = Field(..., ge=0.0, le=1.0)
    neuroticism: float = Field(..., ge=0.0, le=1.0)
    model_config = ConfigDict(from_attributes=True)


class AttachmentStyle(BaseModel):
    """Attachment style scores (0.0-1.0)."""
    secure: float = Field(..., ge=0.0, le=1.0)
    anxious: float = Field(..., ge=0.0, le=1.0)
    avoidant: float = Field(..., ge=0.0, le=1.0)
    disorganized: float = Field(..., ge=0.0, le=1.0)
    model_config = ConfigDict(from_attributes=True)


class ConflictStyle(BaseModel):
    """Conflict resolution style (0.0-1.0)."""
    pursue: float = Field(..., ge=0.0, le=1.0)
    withdraw: float = Field(..., ge=0.0, le=1.0)
    escalate: float = Field(..., ge=0.0, le=1.0)
    need_space_first: float = Field(..., ge=0.0, le=1.0)
    check_in_gently: float = Field(..., ge=0.0, le=1.0)
    model_config = ConfigDict(from_attributes=True)


class SocialEnergy(BaseModel):
    """Social energy profile (0.0-1.0)."""
    recharges_alone: float = Field(..., ge=0.0, le=1.0)
    recharges_with_others: float = Field(..., ge=0.0, le=1.0)
    group_comfort: float = Field(..., ge=0.0, le=1.0)
    one_on_one_preference: float = Field(..., ge=0.0, le=1.0)
    model_config = ConfigDict(from_attributes=True)


class SituationDetail(BaseModel):
    """A specific hard situation."""
    situation: str
    trait_rating: int = Field(..., ge=1, le=5)
    what_helps: str
    model_config = ConfigDict(from_attributes=True)


class EmotionalProfileBase(BaseModel):
    """Base emotional profile fields (PRIVATE - never exposed to other users)."""
    big_five: Optional[BigFive] = None
    attachment: Optional[AttachmentStyle] = None
    conflict_style: Optional[ConflictStyle] = None
    social_energy: Optional[SocialEnergy] = None
    easy_situations: Optional[List[str]] = Field(default_factory=list)
    hard_situations: Optional[List[SituationDetail]] = Field(default_factory=list)
    input_hash: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class EmotionalProfileCreate(EmotionalProfileBase):
    """Create emotional profile request."""
    # user_id is inferred from auth token, not required in request
    user_id: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class EmotionalProfileUpdate(EmotionalProfileBase):
    """Update emotional profile request (all optional)."""
    model_config = ConfigDict(from_attributes=True)


class EmotionalProfileResponse(EmotionalProfileBase):
    """Emotional profile response (only for the owning user)."""
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)