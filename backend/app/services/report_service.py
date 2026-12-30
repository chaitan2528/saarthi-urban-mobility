from datetime import datetime, timezone
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    CommunityReport,
    ReportCategory,
    ReportImage,
    ReportStatus,
    ReportStatusHistory,
)
from app.schemas import (
    AdminReportResponse,
    AdminReportsListResponse,
    PublicReportResponse,
    PublicReportsListResponse,
    ReportImageAdminInfo,
    ReportImagePublicInfo,
    ReportStatusHistoryItem,
    ReportStatusUpdateRequest,
    ReportSubmissionInput,
)
from app.services.storage_service import ImageStorageBackend
from app.services.audit_service import record_admin_action

CATEGORY_LABELS: dict[str, tuple[str, str]] = {
    "damaged_roads": ("Damaged Roads", "Potholes, broken pavement, or road damage."),
    "broken_footpaths": ("Broken Footpaths", "Cracked, uneven, or collapsed sidewalks."),
    "missing_wheelchair_ramps": ("Missing Wheelchair Ramps", "Curb or entrance lacking step-free ramp."),
    "blocked_pedestrian_pathways": ("Blocked Pedestrian Pathways", "Obstructions blocking pedestrian movement."),
    "inaccessible_bus_stops": ("Inaccessible Bus Stops", "Bus stop missing shelter, seating, or safe boarding."),
    "missing_tactile_paving": ("Missing Tactile Paving", "Absent or damaged tactile guidance tiles."),
    "unsafe_pedestrian_crossings": ("Unsafe Pedestrian Crossings", "Missing zebra crossing, signal, or lighting."),
    "other": ("Other", "Other public urban mobility issue."),
}

STATUS_LABELS: dict[str, str] = {
    "submitted": "Submitted",
    "under_review": "Under Review",
    "verified": "Verified",
    "in_progress": "In Progress",
    "resolved": "Resolved",
    "rejected": "Rejected",
}

ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    "submitted": {"under_review", "verified", "rejected"},
    "under_review": {"verified", "in_progress", "resolved", "rejected"},
    "verified": {"in_progress", "resolved", "rejected"},
    "in_progress": {"resolved", "rejected"},
    "resolved": set(),
    "rejected": {"under_review"},
}


class InvalidReportCategoryError(Exception):
    """Raised when a requested report category slug does not exist."""


class InvalidStatusTransitionError(Exception):
    """Raised when a requested lifecycle status transition is disallowed."""


class ReportNotFoundError(Exception):
    """Raised when a report_id does not exist."""


def _get_or_create_category(db: Session, slug: str) -> ReportCategory:
    if slug not in CATEGORY_LABELS:
        raise InvalidReportCategoryError(f"Unsupported report category: '{slug}'.")
    existing = db.scalar(select(ReportCategory).where(ReportCategory.slug == slug))
    if existing is not None:
        return existing
    name, desc = CATEGORY_LABELS[slug]
    created = ReportCategory(slug=slug, name=name, description=desc)
    db.add(created)
    db.flush()
    return created


def _get_or_create_status(db: Session, slug: str) -> ReportStatus:
    if slug not in STATUS_LABELS:
        raise InvalidStatusTransitionError(f"Unsupported report status: '{slug}'.")
    existing = db.scalar(select(ReportStatus).where(ReportStatus.slug == slug))
    if existing is not None:
        return existing
    created = ReportStatus(slug=slug, name=STATUS_LABELS[slug])
    db.add(created)
    db.flush()
    return created


def _to_public_response(report: CommunityReport) -> PublicReportResponse:
    images = [
        ReportImagePublicInfo(
            id=img.id,
            content_type=img.content_type,
            file_size_bytes=img.file_size_bytes,
            created_at=img.created_at,
        )
        for img in report.images
    ]
    return PublicReportResponse(
        id=report.id,
        category=report.category.slug,
        category_name=report.category.name,
        title=report.title,
        description=report.description,
        location_name=report.location_name,
        latitude=report.latitude,
        longitude=report.longitude,
        reporter_name=None,
        status=report.status.slug,
        status_name=report.status.name,
        data_status=report.data_status,
        has_image=len(images) > 0,
        images=images,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


def _to_admin_response(report: CommunityReport) -> AdminReportResponse:
    history = [
        ReportStatusHistoryItem(
            id=entry.id,
            previous_status=(
                entry.previous_status.slug if entry.previous_status else None
            ),
            new_status=entry.new_status.slug,
            updated_by=entry.updated_by,
            note=entry.note,
            changed_at=entry.changed_at,
        )
        for entry in report.status_history
    ]
    images = [
        ReportImageAdminInfo(
            id=img.id,
            storage_key=img.storage_key,
            storage_backend=img.storage_backend,
            content_type=img.content_type,
            file_size_bytes=img.file_size_bytes,
            created_at=img.created_at,
        )
        for img in report.images
    ]
    return AdminReportResponse(
        id=report.id,
        category=report.category.slug,
        category_name=report.category.name,
        title=report.title,
        description=report.description,
        location_name=report.location_name,
        latitude=report.latitude,
        longitude=report.longitude,
        reporter_name=report.reporter_name,
        reporter_contact=report.reporter_contact,
        status=report.status.slug,
        status_name=report.status.name,
        data_status=report.data_status,
        images=images,
        status_history=history,
        created_at=report.created_at,
        updated_at=report.updated_at,
    )


async def submit_report(
    db: Session,
    *,
    data: ReportSubmissionInput,
    image: UploadFile | None,
    storage: ImageStorageBackend,
    owner_id: UUID,
    actor: str,
) -> PublicReportResponse:
    """Create a community report in 'submitted' status with optional validated image."""
    category = _get_or_create_category(db, data.category)
    submitted_status = _get_or_create_status(db, "submitted")

    stored_image = await storage.save_image(image) if image is not None else None

    try:
        report = CommunityReport(
            user_id=owner_id,
            title=data.title,
            description=data.description,
            location_name=data.location_name,
            latitude=data.latitude,
            longitude=data.longitude,
            reporter_name=data.reporter_name,
            reporter_contact=data.reporter_contact,
            category_id=category.id,
            status_id=submitted_status.id,
            data_status="community_reported",
        )
        db.add(report)
        db.flush()

        history_entry = ReportStatusHistory(
            report_id=report.id,
            previous_status_id=None,
            new_status_id=submitted_status.id,
            updated_by=actor,
            note="Initial report submission.",
        )
        db.add(history_entry)

        if stored_image is not None:
            db.add(
                ReportImage(
                    report_id=report.id,
                    storage_key=stored_image.storage_key,
                    storage_backend=stored_image.storage_backend,
                    content_type=stored_image.content_type,
                    file_size_bytes=stored_image.file_size_bytes,
                )
            )

        db.commit()
        db.refresh(report)
    except Exception:
        db.rollback()
        if stored_image is not None:
            storage.delete_image(stored_image.storage_key)
        raise

    return _to_public_response(report)


def _build_filtered_query(
    *,
    category: str | None = None,
    status_slug: str | None = None,
    search: str | None = None,
):
    stmt = select(CommunityReport).options(
        joinedload(CommunityReport.category),
        joinedload(CommunityReport.status),
        joinedload(CommunityReport.images),
    )
    count_stmt = select(func.count(CommunityReport.id))

    if category:
        stmt = stmt.join(CommunityReport.category).where(
            ReportCategory.slug == category
        )
        count_stmt = count_stmt.join(CommunityReport.category).where(
            ReportCategory.slug == category
        )

    if status_slug:
        stmt = stmt.join(CommunityReport.status).where(
            ReportStatus.slug == status_slug
        )
        count_stmt = count_stmt.join(CommunityReport.status).where(
            ReportStatus.slug == status_slug
        )

    if search:
        pattern = f"%{search.strip()}%"
        cond = or_(
            CommunityReport.title.ilike(pattern),
            CommunityReport.location_name.ilike(pattern),
        )
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)

    return stmt, count_stmt


def list_public_reports(
    db: Session,
    *,
    limit: int = 20,
    offset: int = 0,
    category: str | None = None,
    status_slug: str | None = None,
    search: str | None = None,
    owner_id: UUID | None = None,
) -> PublicReportsListResponse:
    stmt, count_stmt = _build_filtered_query(
        category=category, status_slug=status_slug, search=search
    )
    if owner_id is not None:
        stmt = stmt.where(CommunityReport.user_id == owner_id)
        count_stmt = count_stmt.where(CommunityReport.user_id == owner_id)
    total = db.scalar(count_stmt) or 0
    rows = (
        db.scalars(
            stmt.order_by(CommunityReport.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        .unique()
        .all()
    )
    return PublicReportsListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[_to_public_response(r) for r in rows],
    )


def list_owned_reports(db: Session, *, owner_id: UUID, limit: int = 20, offset: int = 0) -> PublicReportsListResponse:
    return list_public_reports(db, owner_id=owner_id, limit=limit, offset=offset)


def get_public_report(db: Session, report_id: UUID) -> PublicReportResponse:
    report = db.scalar(
        select(CommunityReport)
        .options(
            joinedload(CommunityReport.category),
            joinedload(CommunityReport.status),
            joinedload(CommunityReport.images),
        )
        .where(CommunityReport.id == report_id)
    )
    if report is None:
        raise ReportNotFoundError("Community report not found.")
    return _to_public_response(report)


def list_admin_reports(
    db: Session,
    *,
    limit: int = 20,
    offset: int = 0,
    category: str | None = None,
    status_slug: str | None = None,
    search: str | None = None,
) -> AdminReportsListResponse:
    stmt, count_stmt = _build_filtered_query(
        category=category, status_slug=status_slug, search=search
    )
    stmt = stmt.options(
        joinedload(CommunityReport.status_history).joinedload(
            ReportStatusHistory.previous_status
        ),
        joinedload(CommunityReport.status_history).joinedload(
            ReportStatusHistory.new_status
        ),
    )
    total = db.scalar(count_stmt) or 0
    rows = (
        db.scalars(
            stmt.order_by(CommunityReport.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        .unique()
        .all()
    )
    return AdminReportsListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[_to_admin_response(r) for r in rows],
    )


def update_report_status(
    db: Session,
    *,
    report_id: UUID,
    payload: ReportStatusUpdateRequest,
    actor: str,
    actor_user_id: UUID | None = None,
) -> AdminReportResponse:
    report = db.scalar(
        select(CommunityReport)
        .options(
            joinedload(CommunityReport.category),
            joinedload(CommunityReport.status),
            joinedload(CommunityReport.images),
            joinedload(CommunityReport.status_history).joinedload(
                ReportStatusHistory.previous_status
            ),
            joinedload(CommunityReport.status_history).joinedload(
                ReportStatusHistory.new_status
            ),
        )
        .where(CommunityReport.id == report_id)
    )
    if report is None:
        raise ReportNotFoundError("Community report not found.")

    current_slug = report.status.slug
    target_slug = payload.status
    allowed = ALLOWED_STATUS_TRANSITIONS.get(current_slug, set())

    if target_slug not in allowed:
        allowed_list = ", ".join(sorted(allowed)) if allowed else "none (terminal state)"
        raise InvalidStatusTransitionError(
            f"Cannot transition report from '{current_slug}' to '{target_slug}'. "
            f"Allowed transitions: {allowed_list}."
        )

    new_status = _get_or_create_status(db, target_slug)
    previous_status_id = report.status_id

    report.status_id = new_status.id
    report.status = new_status
    report.updated_at = datetime.now(timezone.utc)
    if target_slug == "verified":
        report.data_status = "verified"

    history_entry = ReportStatusHistory(
        report_id=report.id,
        previous_status_id=previous_status_id,
        new_status_id=new_status.id,
        updated_by=actor,
        note=payload.note,
    )
    db.add(history_entry)
    db.commit()
    db.refresh(report)
    response = _to_admin_response(report)
    record_admin_action(
        db,
        actor_user_id=actor_user_id,
        actor_label=actor,
        action="report.status.update",
        target_type="community_report",
        target_id=str(report.id),
        details={"status": target_slug},
    )
    db.commit()

    return response
