"""Authentication API endpoints."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.config import settings
from freq_app.core.database import get_db as get_session
from freq_app.services.auth import AuthService
from freq_app.schemas.auth import (
    SignupRequest, SignupResponse,
    LoginRequest, LoginResponse,
    TokenResponse, MagicLinkRequest, MagicLinkResponse,
    RefreshTokenRequest,
)
from freq_app.schemas.user import UserResponse
from freq_app.models.user import User


router = APIRouter(prefix="/auth", tags=["auth"])

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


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


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
async def signup(
    request: SignupRequest,
    session: AsyncSession = Depends(get_session),
):
    """Create a new user account."""
    auth_service = AuthService(session)

    # Parse date of birth
    try:
        dob = datetime.fromisoformat(request.date_of_birth).date()
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date_of_birth format. Use YYYY-MM-DD",
        )

    # Check age
    today = datetime.now().date()
    age = today.year - dob.year - (
        (today.month, today.day) < (dob.month, dob.day)
    )
    if age < 18:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Must be 18 or older to sign up",
        )

    try:
        user = await auth_service.create_user(
            email=request.email,
            password=request.password,
            first_name=request.first_name,
            date_of_birth=dob,
            city=request.city,
            gender=request.gender,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    await session.commit()

    return SignupResponse(
        user_id=str(user.id),
        email=user.email,
        first_name=user.first_name,
        message="Account created successfully. Please complete your profile.",
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    session: AsyncSession = Depends(get_session),
):
    """Log in with email and password."""
    auth_service = AuthService(session)

    user = await auth_service.authenticate(request.email, request.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    access_token, expire = auth_service.create_access_token(str(user.id))
    refresh_token, _ = auth_service.create_refresh_token(str(user.id))

    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=int((expire - datetime.now(timezone.utc)).total_seconds()),
        user_id=str(user.id),
        first_name=user.first_name,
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


@router.post("/magic-link", response_model=MagicLinkResponse)
async def request_magic_link(
    request: MagicLinkRequest,
    session: AsyncSession = Depends(get_session),
):
    """Request a magic login link via email."""
    auth_service = AuthService(session)
    await auth_service.request_magic_link(request.email)
    return MagicLinkResponse()


@router.get("/me", response_model=UserResponse)
async def get_me(
    current_user: User = Depends(get_current_user),
):
    """Get current user's profile."""
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        first_name=current_user.first_name,
        date_of_birth=current_user.date_of_birth,
        city=current_user.city or "",
        gender=current_user.gender,
        is_verified=current_user.is_verified,
        is_active=current_user.is_active,
        created_at=current_user.created_at,
        age=current_user.age,
    )


@router.post("/logout")
async def logout(
    response: Response,
    current_user: User = Depends(get_current_user),
):
    """Log out (client-side token removal)."""
    # In a stateless JWT system, logout is client-side
    # Could implement token blacklist here if needed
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