"""Authentication service with password hashing and JWT tokens."""
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
import hashlib

import bcrypt
from jose import jwt, JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.models.user import User


class AuthService:
    """Handle authentication: password hashing, JWT tokens, user verification."""

    # Token settings
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days
    REFRESH_TOKEN_EXPIRE_DAYS = 30

    def __init__(self, session: AsyncSession):
        self.session = session

    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt."""
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
        return hashed.decode("utf-8")

    def verify_password(self, password: str, password_hash: str) -> bool:
        """Verify a password against its hash."""
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except Exception:
            return False

    def create_access_token(self, user_id: str, expires_delta: Optional[timedelta] = None) -> Tuple[str, datetime]:
        """Create a JWT access token."""
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(minutes=self.ACCESS_TOKEN_EXPIRE_MINUTES)

        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": "access"
        }
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=self.ALGORITHM)
        return encoded_jwt, expire

    def create_refresh_token(self, user_id: str) -> Tuple[str, datetime]:
        """Create a JWT refresh token."""
        expire = datetime.now(timezone.utc) + timedelta(days=self.REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": "refresh"
        }
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=self.ALGORITHM)
        return encoded_jwt, expire

    def decode_token(self, token: str) -> Optional[dict]:
        """Decode and validate a JWT token."""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[self.ALGORITHM])
            return payload
        except JWTError:
            return None

    def verify_token_type(self, token: str, expected_type: str) -> Optional[str]:
        """Verify token and return user_id if valid and correct type."""
        payload = self.decode_token(token)
        if not payload:
            return None
        if payload.get("type") != expected_type:
            return None
        return payload.get("sub")

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        result = await self.session.execute(
            select(User).where(User.email == email.lower())
        )
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        from uuid import UUID
        result = await self.session.execute(
            select(User).where(User.id == UUID(user_id))
        )
        return result.scalar_one_or_none()

    async def create_user(
        self,
        email: str,
        password: str,
        first_name: str,
        date_of_birth: datetime,
        city: str,
        gender: str,
    ) -> User:
        """Create a new user with default preferences."""
        # Check if email exists
        existing = await self.get_user_by_email(email)
        if existing:
            raise ValueError("Email already registered")

        # Hash password
        password_hash = self.hash_password(password)

        # Create user
        user = User(
            email=email.lower(),
            password_hash=password_hash,
            first_name=first_name,
            date_of_birth=date_of_birth,
            city=city,
            gender=gender,
            is_verified=False,  # Will be verified via magic link or email
            is_active=True,
        )
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user)

        # Create default preferences
        from freq_app.models.preference import Preference
        default_prefs = Preference(
            user_id=user.id,
            min_age=18,
            max_age=99,
            genders_of_interest=["everyone"],
            cities_of_interest=[],
            max_distance_km=50,
        )
        self.session.add(default_prefs)
        await self.session.flush()

        return user

    async def authenticate(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password."""
        user = await self.get_user_by_email(email)
        if not user:
            return None
        if not user.is_active:
            return None
        if not self.verify_password(password, user.password_hash):
            return None
        return user

    async def request_magic_link(self, email: str) -> bool:
        """Request a magic link for login (placeholder - would send email in production)."""
        user = await self.get_user_by_email(email)
        if not user:
            # Don't reveal if email exists
            return True

        # In production, generate a secure token and send via email
        # For now, just return success
        return True

    async def verify_magic_link(self, token: str) -> Optional[User]:
        """Verify a magic link token (placeholder)."""
        # In production, decode token and verify user
        # For now, return None
        return None

    def generate_verification_token(self) -> str:
        """Generate a secure verification token."""
        return secrets.token_urlsafe(32)

    def hash_token(self, token: str) -> str:
        """Hash a token for storage."""
        return hashlib.sha256(token.encode()).hexdigest()

    async def delete_user(self, user_id: str) -> bool:
        """Delete a user and all associated data (cascade)."""
        from uuid import UUID
        from sqlalchemy import delete
        from freq_app.models.match import Match
        from freq_app.models.swipe import Swipe
        from freq_app.models.block import Block
        from freq_app.models.report import Report
        from freq_app.models.pair_score import PairScore

        user = await self.get_user_by_id(user_id)
        if not user:
            return False

        uid = UUID(user_id)

        # Explicitly delete matches where user is involved (both user_a and user_b)
        await self.session.execute(
            delete(Match).where(
                (Match.user_a_id == uid) | (Match.user_b_id == uid)
            )
        )

        # Explicitly delete swipes where user is involved
        await self.session.execute(
            delete(Swipe).where(
                (Swipe.swiper_id == uid) | (Swipe.swiped_id == uid)
            )
        )

        # Explicitly delete blocks where user is involved
        await self.session.execute(
            delete(Block).where(
                (Block.blocker_id == uid) | (Block.blocked_id == uid)
            )
        )

        # Explicitly delete reports where user is involved
        await self.session.execute(
            delete(Report).where(
                (Report.reporter_id == uid) | (Report.reported_id == uid)
            )
        )

        # Explicitly delete pair scores where user is involved
        await self.session.execute(
            delete(PairScore).where(
                (PairScore.user_a_id == uid) | (PairScore.user_b_id == uid)
            )
        )

        # Now delete the user (cascade will handle profile, emotional_profile, preferences)
        await self.session.delete(user)
        await self.session.flush()
        return True