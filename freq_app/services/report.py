"""Report service - handle user reports."""
from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from freq_app.models.report import Report
from freq_app.models.user import User
from freq_app.schemas.report import ReportRequest, ReportResponse, ReportListResponse
from freq_app.schemas.user import UserProfilePublic


class ReportService:
    """Handle user reports."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_report(self, reporter_id: str, report_request: ReportRequest) -> ReportResponse:
        """Create a report on another user."""
        reported_id = report_request.reported_user_id

        reporter_uid = UUID(reporter_id)
        reported_uid = UUID(reported_id)

        # Validate
        if reporter_uid == reported_uid:
            raise ValueError("Cannot report yourself")

        reported_user = await self.session.get(User, reported_uid)
        if not reported_user:
            raise ValueError("User not found")

        # Create report
        report = Report(
            reporter_id=reporter_uid,
            reported_id=reported_uid,
            reason=report_request.reason,
            description=report_request.description,
            status="pending",
        )
        self.session.add(report)
        await self.session.flush()
        await self.session.refresh(report)
        await self.session.commit()

        return ReportResponse(
            report_id=str(report.id),
            reported_user=UserProfilePublic(
                id=str(reported_user.id),
                display_name=reported_user.display_name,
                age=reported_user.age,
                city=reported_user.city or "",
                gender=reported_user.gender,
            ),
            reason=report.reason,
            description=report.description,
            status=report.status,
            created_at=report.created_at,
            message="Report submitted successfully. Our team will review it.",
        )

    async def get_reports(self, status: Optional[str] = None, limit: int = 50) -> ReportListResponse:
        """Get reports (admin only)."""
        query = select(Report).order_by(Report.created_at.desc())
        if status:
            query = query.where(Report.status == status)
        query = query.limit(limit)

        result = await self.session.execute(query)
        reports = result.scalars().all()

        report_responses = []
        for report in reports:
            reporter = await self.session.get(User, report.reporter_id)
            reported = await self.session.get(User, report.reported_id)

            report_responses.append(ReportResponse(
                report_id=str(report.id),
                reported_user=UserProfilePublic(
                    id=str(reported.id),
                    display_name=reported.display_name,
                    age=reported.age,
                    city=reported.city or "",
                    gender=reported.gender,
                ) if reported else UserProfilePublic(
                    id=str(report.reported_id),
                    display_name="Unknown",
                    age=0,
                    city="",
                    gender="",
                ),
                reason=report.reason,
                description=report.description,
                status=report.status,
                created_at=report.created_at,
            ))

        return ReportListResponse(
            reports=report_responses,
            total_count=len(report_responses),
        )

    async def update_report_status(self, report_id: str, status: str) -> Optional[Report]:
        """Update report status (admin only)."""
        report = await self.session.get(Report, UUID(report_id))
        if not report:
            return None

        report.status = status
        await self.session.flush()
        await self.session.refresh(report)
        return report