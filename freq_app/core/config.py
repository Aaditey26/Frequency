"""Application configuration."""
import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    # Database
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./frequency.db",
        description="Database connection URL"
    )

    # Security
    SECRET_KEY: str = Field(
        default="dev-secret-change-in-production",
        description="Secret key for JWT tokens (legacy, used for invite code signing)"
    )
    ALGORITHM: str = "HS256"

    # App
    APP_NAME: str = "Frequency"
    DEBUG: bool = True

    # Prototype: invite code for quick start (required in non-dev mode)
    APP_INVITE_CODE: str = Field(
        default="dev-invite-123",
        description="Invite code for quick start sign-up. Must be set in production."
    )
    IS_DEV_MODE: bool = Field(
        default=True,
        description="If false, APP_INVITE_CODE must be set and not the default"
    )

    # Matching pipeline
    STAGE1_SHORTLIST_K: int = 100
    STAGE2_SIMULATION_RUNS: int = 100
    SIMULATION_SEED: int = 42
    SATISFACTION_THRESHOLD: float = 0.45
    MAX_UNRESOLVED_CONFLICTS: int = 2

    # Feed
    FEED_BATCH_SIZE: int = 10
    EXPLORATION_SHARE: float = 0.15  # 15% exploration
    FEED_EXPLORATION_SHARE: float = 0.2  # 20% exploration for feed sampling

    # Rate limiting
    SWIPE_RATE_LIMIT: int = 60  # per minute

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8501"]

    # Feature flags
    ENABLE_SIMULATION_STAGE2: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()