from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db, get_settings
from app.dependencies import AuthorizationContext, require_permission
from app.schemas import (
    AdminReportResponse,
    AdminReportsListResponse,
    ModuleStatusResponse,
    PublicReportResponse,
    PublicReportsListResponse,
    ReportCategorySlug,
    ReportStatusSlug,
    ReportStatusUpdateRequest,
    ReportSubmissionInput,
)
from app.services.report_service import (
    InvalidReportCategoryError,
    InvalidStatusTransitionError,
    ReportNotFoundError,
    get_public_report,
    list_admin_reports,
    list_owned_reports,
    list_public_reports,
    submit_report,
    update_report_status,
)
from app.services.storage_service import (
    ImageStorageBackend,
    ImageValidationError,
    LocalDiskStorageBackend,
)

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])

require_report_create = require_permission("reports:create", csrf=True)
require_report_moderation = require_permission(
    "reports:moderate", csrf=True, allow_legacy_admin_token=True
)


def get_storage_backend() -> ImageStorageBackend:
    settings = get_settings()
    return LocalDiskStorageBackend(
        base_dir=settings.upload_dir,
        max_size_bytes=settings.max_upload_size_bytes,
    )


@router.get("/status", response_model=ModuleStatusResponse)
def reports_status() -> ModuleStatusResponse:
    return ModuleStatusResponse(
        module="reports",
        status="active",
        message=(
            "Community reporting and issue lifecycle management are active. "
            "Submitted reports remain unverified until reviewed by an administrator."
        ),
    )


@router.post(
    "/",
    response_model=PublicReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a community mobility or accessibility report",
)
async def create_report(
    category: Annotated[str, Form(...)],
    title: Annotated[str, Form(...)],
    description: Annotated[str, Form(...)],
    location_name: Annotated[str | None, Form()] = None,
    latitude: Annotated[float | None, Form()] = None,
    longitude: Annotated[float | None, Form()] = None,
    reporter_name: Annotated[str | None, Form()] = None,
    reporter_contact: Annotated[str | None, Form()] = None,
    image: Annotated[UploadFile | None, File()] = None,
    authz: AuthorizationContext = Depends(require_report_create),
    db: Session = Depends(get_db),
    storage: ImageStorageBackend = Depends(get_storage_backend),
) -> PublicReportResponse:
    try:
        validated = ReportSubmissionInput(
            category=category,  # type: ignore[arg-type]
            title=title,
            description=description,
            location_name=location_name,
            latitude=latitude,
            longitude=longitude,
            reporter_name=reporter_name,
            reporter_contact=reporter_contact,
        )
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=exc.errors(include_url=False, include_input=False),
        ) from exc

    try:
        return await submit_report(
            db,
            data=validated,
            image=image,
            storage=storage,
            owner_id=authz.auth.user.id if authz.auth is not None else UUID(int=0),
            actor=authz.actor,
        )
    except InvalidReportCategoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except ImageValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while saving report.",
        ) from exc


@router.get(
    "/",
    response_model=PublicReportsListResponse,
    summary="List public community reports",
)
def get_public_reports(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    category: ReportCategorySlug | None = Query(default=None),
    status_filter: ReportStatusSlug | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
) -> PublicReportsListResponse:
    try:
        return list_public_reports(
            db,
            limit=limit,
            offset=offset,
            category=category,
            status_slug=status_filter,
            search=q,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while listing reports.",
        ) from exc


@router.get(
    "/admin",
    response_model=AdminReportsListResponse,
    summary="Admin view of community reports including contact & status history",
)
def get_admin_reports(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    category: ReportCategorySlug | None = Query(default=None),
    status_filter: ReportStatusSlug | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None, min_length=1, max_length=100),
    _: AuthorizationContext = Depends(require_report_moderation),
    db: Session = Depends(get_db),
) -> AdminReportsListResponse:
    try:
        return list_admin_reports(
            db,
            limit=limit,
            offset=offset,
            category=category,
            status_slug=status_filter,
            search=q,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while listing admin reports.",
        ) from exc


@router.get(
    "/mine",
    response_model=PublicReportsListResponse,
    summary="List reports submitted by the authenticated user",
)
def get_my_reports(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    auth: AuthorizationContext = Depends(require_permission("reports:read_own")),
    db: Session = Depends(get_db),
) -> PublicReportsListResponse:
    if auth.auth is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    return list_owned_reports(db, owner_id=auth.auth.user.id, limit=limit, offset=offset)


@router.get(
    "/{report_id}",
    response_model=PublicReportResponse,
    summary="Get public details for a single community report",
)
def get_report_detail(
    report_id: UUID,
    db: Session = Depends(get_db),
) -> PublicReportResponse:
    try:
        return get_public_report(db, report_id)
    except ReportNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while retrieving report.",
        ) from exc


@router.patch(
    "/{report_id}/status",
    response_model=AdminReportResponse,
    summary="Admin-protected report lifecycle status transition",
)
def patch_report_status(
    report_id: UUID,
    payload: ReportStatusUpdateRequest,
    authz: AuthorizationContext = Depends(require_report_moderation),
    db: Session = Depends(get_db),
) -> AdminReportResponse:
    try:
        return update_report_status(
            db,
            report_id=report_id,
            payload=payload,
            actor=authz.actor,
            actor_user_id=authz.auth.user.id if authz.auth is not None else None,
        )
    except ReportNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except InvalidStatusTransitionError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while updating report status.",
        ) from exc
