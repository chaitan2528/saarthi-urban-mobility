import secrets
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db, get_settings
from app.schemas import (
    AccessibilityAssessRequest,
    AccessibilityAssessResponse,
    AccessibilityLocationResponse,
    AccessibilityLocationsListResponse,
    AccessibilityLocationUpdateRequest,
    AccessibilityStatusType,
    ModuleStatusResponse,
)
from app.services.accessibility_service import (
    assess_accessibility,
    get_accessibility_location,
    list_accessibility_locations,
    update_accessibility_location,
)

router = APIRouter(prefix="/api/v1/accessibility", tags=["Accessibility"])


def require_admin_token(
    x_admin_token: str | None = Header(default=None, alias="X-Admin-Token"),
) -> None:
    """Protect administrative write operations without hardcoded credentials."""
    configured = get_settings().admin_api_token.strip()
    if not configured:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Administrative write operations are disabled until "
                "ADMIN_API_TOKEN is configured."
            ),
        )
    if not x_admin_token or not secrets.compare_digest(x_admin_token, configured):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing administrative credentials.",
        )


@router.get("/status", response_model=ModuleStatusResponse)
def accessibility_status() -> ModuleStatusResponse:
    return ModuleStatusResponse(
        module="accessibility",
        status="active",
        message=(
            "Evidence-based accessibility lookup and deterministic assessment "
            "are active. Unknown attributes are never classified as accessible."
        ),
    )


@router.get(
    "/locations",
    response_model=AccessibilityLocationsListResponse,
    summary="List recorded accessibility locations",
)
def get_locations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    q: str | None = Query(default=None, min_length=1, max_length=100),
    data_status: AccessibilityStatusType | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AccessibilityLocationsListResponse:
    try:
        return list_accessibility_locations(
            db,
            limit=limit,
            offset=offset,
            query=q,
            data_status=data_status,
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while retrieving accessibility locations.",
        ) from exc


@router.get(
    "/locations/{location_id}",
    response_model=AccessibilityLocationResponse,
    summary="Get accessibility details for a single location",
)
def get_location_detail(
    location_id: UUID,
    db: Session = Depends(get_db),
) -> AccessibilityLocationResponse:
    try:
        record = get_accessibility_location(db, location_id)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while retrieving location details.",
        ) from exc

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Accessibility location record not found.",
        )
    return AccessibilityLocationResponse.model_validate(record)


@router.post(
    "/assess",
    response_model=AccessibilityAssessResponse,
    summary="Deterministically assess accessibility suitability",
)
def assess_location_accessibility(
    payload: AccessibilityAssessRequest,
    db: Session = Depends(get_db),
) -> AccessibilityAssessResponse:
    try:
        return assess_accessibility(db, payload)
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while running accessibility assessment.",
        ) from exc


@router.put(
    "/locations/{location_id}",
    response_model=AccessibilityLocationResponse,
    dependencies=[Depends(require_admin_token)],
    summary="Admin-protected update for an accessibility record",
)
def update_location_record(
    location_id: UUID,
    payload: AccessibilityLocationUpdateRequest,
    db: Session = Depends(get_db),
) -> AccessibilityLocationResponse:
    try:
        record = get_accessibility_location(db, location_id)
        if record is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Accessibility location record not found.",
            )
        updated = update_accessibility_location(db, record, payload)
        return AccessibilityLocationResponse.model_validate(updated)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable while updating accessibility record.",
        ) from exc
