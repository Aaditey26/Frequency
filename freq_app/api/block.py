"""Block API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.block import BlockService
from freq_app.schemas.block import BlockRequest, BlockResponse, BlockListResponse, UnblockRequest
from freq_app.api.auth import get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/block", tags=["block"])


@router.post("", response_model=BlockResponse)
async def block_user(
    request: BlockRequest,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Block a user (requires onboarding complete)."""
    if str(current_user.id) == request.blocked_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot block yourself",
        )

    block_service = BlockService(session)
    try:
        result = await block_service.block_user(str(current_user.id), request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return result


@router.delete("/{user_id}")
async def unblock_user(
    user_id: str,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Unblock a user (requires onboarding complete)."""
    block_service = BlockService(session)
    success = await block_service.unblock_user(str(current_user.id), user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Block not found",
        )

    await session.commit()
    return {"message": "User unblocked successfully"}


@router.get("", response_model=BlockListResponse)
async def get_blocked_users(
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get list of blocked users (requires onboarding complete)."""
    block_service = BlockService(session)
    blocks = await block_service.get_blocked_users(str(current_user.id))
    return blocks