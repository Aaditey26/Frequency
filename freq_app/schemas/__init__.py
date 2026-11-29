"""Pydantic schemas for API request/response models."""
from freq_app.schemas.auth import (
    QuickStartRequest,
    QuickStartResponse,
    DeviceSecretAuthRequest,
    DeviceSecretAuthResponse,
    RecoveryRequest,
    RecoveryResponse,
    TokenResponse,
    RefreshTokenRequest,
)
from freq_app.schemas.user import (
    UserResponse,
    UserCreate,
    UserUpdate,
)
from freq_app.schemas.profile import (
    ProfileResponse,
    ProfileCreate,
    ProfileUpdate,
    TasteDimension,
)
from freq_app.schemas.emotional import (
    EmotionalProfileResponse,
    EmotionalProfileCreate,
    EmotionalProfileUpdate,
    BigFive,
    AttachmentStyle,
    ConflictStyle,
    SocialEnergy,
    SituationDetail,
)
from freq_app.schemas.preference import (
    PreferenceResponse,
    PreferenceCreate,
    PreferenceUpdate,
)
from freq_app.schemas.feed import (
    FeedItem,
    FeedResponse,
    SwipeRequest,
    SwipeResponse,
)
from freq_app.schemas.match import (
    MatchResponse,
    MatchListResponse,
    UnmatchRequest,
)
from freq_app.schemas.block import (
    BlockRequest,
    BlockResponse,
    BlockListResponse,
)
from freq_app.schemas.report import (
    ReportRequest,
    ReportResponse,
)

__all__ = [
    # Auth
    "QuickStartRequest",
    "QuickStartResponse",
    "DeviceSecretAuthRequest",
    "DeviceSecretAuthResponse",
    "RecoveryRequest",
    "RecoveryResponse",
    "TokenResponse",
    "RefreshTokenRequest",
    # User
    "UserResponse",
    "UserCreate",
    "UserUpdate",
    # Profile
    "ProfileResponse",
    "ProfileCreate",
    "ProfileUpdate",
    "TasteDimension",
    # Emotional
    "EmotionalProfileResponse",
    "EmotionalProfileCreate",
    "EmotionalProfileUpdate",
    "BigFive",
    "AttachmentStyle",
    "ConflictStyle",
    "SocialEnergy",
    "SituationDetail",
    # Preference
    "PreferenceResponse",
    "PreferenceCreate",
    "PreferenceUpdate",
    # Feed
    "FeedItem",
    "FeedResponse",
    "SwipeRequest",
    "SwipeResponse",
    # Match
    "MatchResponse",
    "MatchListResponse",
    "UnmatchRequest",
    # Block
    "BlockRequest",
    "BlockResponse",
    "BlockListResponse",
    # Report
    "ReportRequest",
    "ReportResponse",
]