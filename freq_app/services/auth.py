"""Authentication service with device secret authentication for quick start prototype."""
import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from jose import jwt, JWTError
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.models.user import User


class AuthService:
    """Handle authentication: device secret hashing, JWT tokens, user verification."""

    # Token settings
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 365  # 1 year for prototype
    REFRESH_TOKEN_EXPIRE_DAYS = 30

    def __init__(self, session: AsyncSession):
        self.session = session

    def hash_device_secret(self, device_secret: str) -> str:
        """Hash a device secret using SHA-256."""
        return hashlib.sha256(device_secret.encode("utf-8")).hexdigest()

    def verify_device_secret(self, device_secret: str, device_secret_hash: str) -> bool:
        """Verify a device secret against its hash."""
        return hashlib.sha256(device_secret.encode("utf-8")).hexdigest() == device_secret_hash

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

    def generate_device_secret(self) -> str:
        """Generate a secure device secret (32 bytes = 256 bits)."""
        return secrets.token_urlsafe(32)

    def generate_recovery_code(self) -> str:
        """Generate a one-time recovery code."""
        return secrets.token_urlsafe(24)

    def hash_token(self, token: str) -> str:
        """Hash a token for storage."""
        return hashlib.sha256(token.encode()).hexdigest()

    async def get_user_by_display_name(self, display_name: str) -> Optional[User]:
        """Get user by display name (for invite code validation)."""
        result = await self.session.execute(
            select(User).where(User.display_name == display_name)
        )
        return result.scalar_one_or_none()

    async def get_user_by_device_secret(self, device_secret: str) -> Optional[User]:
        """Get user by device secret with relationships needed for onboarding_complete.

        Uses populate_existing=True and expire to ensure relationships are refreshed
        even if the user is already in the session's identity map.
        """
        device_secret_hash = self.hash_device_secret(device_secret)
        # First, get the user ID to expire if exists
        from uuid import UUID
        from sqlalchemy import select as sa_select
        id_result = await self.session.execute(
            sa_select(User.id).where(User.device_secret_hash == device_secret_hash)
        )
        user_id = id_result.scalar_one_or_none()
        if user_id:
            from sqlalchemy import inspect
            existing = await self.session.get(User, user_id)
            if existing:
                self.session.expire(existing, attribute_names=["profile", "emotional_profile", "preferences"])

        result = await self.session.execute(
            select(User)
            .options(
                selectinload(User.profile),
                selectinload(User.emotional_profile),
                selectinload(User.preferences),
            )
            .execution_options(populate_existing=True)
            .where(User.device_secret_hash == device_secret_hash)
        )
        return result.scalar_one_or_none()

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID with relationships needed for onboarding_complete.

        Uses populate_existing=True and expire to ensure relationships are refreshed
        even if the user is already in the session's identity map.
        """
        from uuid import UUID
        # First, expire any existing user in the session to force reload
        from sqlalchemy import inspect
        existing = await self.session.get(User, UUID(user_id))
        if existing:
            self.session.expire(existing, attribute_names=["profile", "emotional_profile", "preferences"])

        result = await self.session.execute(
            select(User)
            .options(
                selectinload(User.profile),
                selectinload(User.emotional_profile),
                selectinload(User.preferences),
            )
            .execution_options(populate_existing=True)
            .where(User.id == UUID(user_id))
        )
        return result.scalar_one_or_none()

    async def create_user_quick_start(
        self,
        display_name: str,
        gender: str,
        age: int,
        city: str | None,
        invite_code: str,
    ) -> tuple[User, str, str | None]:
        """Create a new user via quick start with device secret."""
        # Validate invite code
        if not settings.IS_DEV_MODE and invite_code != settings.APP_INVITE_CODE:
            raise ValueError("Invalid invite code")
        if invite_code != settings.APP_INVITE_CODE and not settings.IS_DEV_MODE:
            raise ValueError("Invite code required in production mode")

        # Check if display name exists
        existing = await self.get_user_by_display_name(display_name)
        if existing:
            raise ValueError("Display name already taken")

        # Generate device secret
        device_secret = self.generate_device_secret()
        device_secret_hash = self.hash_device_secret(device_secret)

        # Generate recovery code (optional)
        recovery_code = self.generate_recovery_code()
        recovery_code_hash = self.hash_token(recovery_code)

        # Create user
        user = User(
            display_name=display_name,
            device_secret_hash=device_secret_hash,
            recovery_code_hash=recovery_code_hash,
            gender=gender,
            age=age,
            city=city,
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

        return user, device_secret, recovery_code

    async def authenticate_device_secret(self, device_secret: str) -> Optional[User]:
        """Authenticate user with device secret."""
        user = await self.get_user_by_device_secret(device_secret)
        if not user:
            return None
        if not user.is_active:
            return None
        return user

    async def recover_account(self, display_name: str, recovery_code: str) -> Optional[tuple[User, str, str | None]]:
        """Recover account using recovery code (one-time use)."""
        user = await self.get_user_by_display_name(display_name)
        if not user or not user.recovery_code_hash:
            return None
        if not self.verify_device_secret(recovery_code, user.recovery_code_hash):
            return None

        # Generate new device secret and recovery code
        new_device_secret = self.generate_device_secret()
        new_device_secret_hash = self.hash_device_secret(new_device_secret)
        new_recovery_code = self.generate_recovery_code()
        new_recovery_code_hash = self.hash_token(new_recovery_code)

        user.device_secret_hash = new_device_secret_hash
        user.recovery_code_hash = new_recovery_code_hash
        await self.session.flush()

        return user, new_device_secret, new_recovery_code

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