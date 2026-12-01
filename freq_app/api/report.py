"""Report API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.core.database import get_db as get_session
from freq_app.services.report import ReportService
from freq_app.schemas.report import ReportRequest, ReportResponse, ReportListResponse
from freq_app.api.auth import get_current_user_onboarded
from freq_app.models.user import User


router = APIRouter(prefix="/report", tags=["report"])


@router.post("", response_model=ReportResponse)
async def create_report(
    request: ReportRequest,
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Report a user (requires onboarding complete)."""
    if str(current_user.id) == request.reported_user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot report yourself",
        )

    report_service = ReportService(session)
    try:
        result = await report_service.create_report(str(current_user.id), request)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return result


@router.get("", response_model=ReportListResponse)
async def get_reports(
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_user_onboarded),
    session: AsyncSession = Depends(get_session),
):
    """Get reports (admin only - placeholder for now, requires onboarding complete)."""
    # In production, add admin check here
    # For now, allow any authenticated user to see reports (for demo)

    report_service = ReportService(session)
    reports = await report_service.get_reports(status=status, limit=limit)
    return reports