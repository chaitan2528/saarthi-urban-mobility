from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import AuthorizationContext, require_permission
from app.models import (
    AccessibilityInfo,
    CommunityReport,
    ReportCategory,
    ReportStatus,
)
from app.schemas import DashboardStatsResponse

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get(
    "/stats",
    response_model=DashboardStatsResponse,
    summary="Get real database record counts",
)
def get_dashboard_stats(
    _: AuthorizationContext = Depends(require_permission("users:manage")),
    db: Session = Depends(get_db),
) -> DashboardStatsResponse:
    """Return actual counts from PostgreSQL tables (zero when unpopulated)."""
    try:
        reports_count = db.scalar(select(func.count(CommunityReport.id))) or 0
        categories_count = db.scalar(select(func.count(ReportCategory.id))) or 0
        statuses_count = db.scalar(select(func.count(ReportStatus.id))) or 0
        accessibility_count = (
            db.scalar(select(func.count(AccessibilityInfo.id))) or 0
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unavailable ({exc.__class__.__name__}).",
        ) from exc

    return DashboardStatsResponse(
        community_reports_count=reports_count,
        report_categories_count=categories_count,
        report_statuses_count=statuses_count,
        accessibility_records_count=accessibility_count,
        generated_at=datetime.now(timezone.utc),
    )
