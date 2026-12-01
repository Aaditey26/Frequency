"""Authentication API endpoints for quick start prototype."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.core.database import get_db as get_session
from freq_app.services.auth import AuthService
from freq_app.schemas.auth import (
    QuickStartRequest, QuickStartResponse,
    DeviceSecretAuthRequest, DeviceSecretAuthResponse,
    RecoveryRequest, RecoveryResponse,
    TokenResponse, RefreshTokenRequest,
)
from freq_app.schemas.user import UserResponse
from freq_app.models.user import User


router = APIRouter(prefix="/auth", tags=["auth"])

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/device-secret")


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    """Get current authenticated user from token."""
    auth_service = AuthService(session)
    user_id = auth_service.verify_token_type(token, "access")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await auth_service.get_user_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )
    return user


async def get_current_user_optional(
    token: Optional[str] = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_session),
) -> Optional[User]:
    """Get current user if token is valid, otherwise None."""
    if not token:
        return None
    try:
        return await get_current_user(token, session)
    except HTTPException:
        return None


async def get_current_user_onboarded(
    current_user: User = Depends(get_current_user),
) -> User:
    """Get current user, ensuring onboarding is complete.

    Raises 403 if onboarding is incomplete.
    """
    if not current_user.onboarding_complete:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Onboarding incomplete. Please complete your profile first.",
            headers={"X-Onboarding-Incomplete": "true"},
        )
    return current_user


@router.post("/quick-start", response_model=QuickStartResponse, status_code=status.HTTP_201_CREATED)
async def quick_start(
    request: QuickStartRequest,
    session: AsyncSession = Depends(get_session),
):
    """Create a new user account via quick start (display name + invite code)."""
    auth_service = AuthService(session)

    # Validate age
    if request.age < 18:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must be 18 or older to sign up",
        )
    if not request.confirmed_adult:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must confirm you are 18+",
        )

    try:
        user, device_secret, recovery_code = await auth_service.create_user_quick_start(
            display_name=request.display_name,
            gender=request.gender,
            age=request.age,
            city=request.city,
            invite_code=request.invite_code,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    await session.commit()

    # Create tokens for immediate login after signup
    access_token, expire = auth_service.create_access_token(str(user.id))
    refresh_token, _ = auth_service.create_refresh_token(str(user.id))

    return QuickStartResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=int((expire - datetime.now(timezone.utc)).total_seconds()),
        refresh_token=refresh_token,
        user_id=str(user.id),
        display_name=user.display_name,
        device_secret=device_secret,
        recovery_code=recovery_code,
        message="Account created! Save your device secret and recovery code.",
    )


@router.post("/device-secret", response_model=DeviceSecretAuthResponse)
async def authenticate_device_secret(
    request: DeviceSecretAuthRequest,
    session: AsyncSession = Depends(get_session),
):
    """Log in with device secret."""
    auth_service = AuthService(session)

    user = await auth_service.authenticate_device_secret(request.device_secret)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid device secret",
        )

    access_token, expire = auth_service.create_access_token(str(user.id))
    refresh_token, _ = auth_service.create_refresh_token(str(user.id))

    return DeviceSecretAuthResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=int((expire - datetime.now(timezone.utc)).total_seconds()),
        refresh_token=refresh_token,
        user_id=str(user.id),
        display_name=user.display_name,
    )


@router.post("/recover", response_model=RecoveryResponse)
async def recover_account(
    request: RecoveryRequest,
    session: AsyncSession = Depends(get_session),
):
    """Recover account using one-time recovery code."""
    auth_service = AuthService(session)

    result = await auth_service.recover_account(request.display_name, request.recovery_code)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid recovery code",
        )

    user, new_device_secret, new_recovery_code = result

    await session.commit()

    access_token, expire = auth_service.create_access_token(str(user.id))
    refresh_token, _ = auth_service.create_refresh_token(str(user.id))

    return RecoveryResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=int((expire - datetime.now(timezone.utc)).total_seconds()),
        refresh_token=refresh_token,
        user_id=str(user.id),
        display_name=user.display_name,
        device_secret=new_device_secret,
        recovery_code=new_recovery_code,
        message="Account recovered! Save your new device secret and recovery code.",
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    session: AsyncSession = Depends(get_session),
):
    """Refresh access token using refresh token."""
    auth_service = AuthService(session)
    user_id = auth_service.verify_token_type(request.refresh_token, "refresh")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user = await auth_service.get_user_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
        )

    access_token, expire = auth_service.create_access_token(user_id)
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=int((expire - datetime.now(timezone.utc)).total_seconds()),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """Get current user's profile."""
    return UserResponse(
        id=str(current_user.id),
        display_name=current_user.display_name,
        age=current_user.age,
        city=current_user.city,
        gender=current_user.gender,
        is_verified=True,  # quick start users are "verified" by invite code
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        onboarding_complete=current_user.onboarding_complete,
    )


@router.post("/logout")
async def logout(
    response: Response,
    current_user: User = Depends(get_current_user),
):
    """Log out (client-side token removal)."""
    return {"message": "Logged out successfully"}


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Delete current user's account and all associated data."""
    auth_service = AuthService(session)
    deleted = await auth_service.delete_user(str(current_user.id))
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    await session.commit()
    return None