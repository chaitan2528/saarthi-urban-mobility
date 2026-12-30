from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import AccessibilityInfo
from app.schemas import (
    AccessibilityAssessRequest,
    AccessibilityAssessResponse,
    AccessibilityCriteriaItem,
    AccessibilityLocationResponse,
    AccessibilityLocationsListResponse,
    AccessibilityLocationUpdateRequest,
)


def normalize_data_status(raw_status: str | None) -> str:
    """Normalize stored data_status to canonical verified | unverified | unknown."""
    if raw_status == "verified":
        return "verified"
    if raw_status == "unverified":
        return "unverified"
    return "unknown"


def _tri_state_label(value: bool | None, *, is_verified: bool) -> str:
    if not is_verified or value is None:
        return "unknown"
    return "accessible" if value else "inaccessible"


@dataclass(frozen=True)
class AccessibilityEvaluation:
    verification_status: str  # "verified" | "unverified" | "unknown"
    assessment_result: str  # "suitable_based_on_verified_data" | "unsuitable_based_on_verified_data" | "insufficient_information"
    wheelchair_accessible: bool | None
    step_free_access: bool | None
    has_seating: bool | None
    tactile_paving: bool | None
    notes: str
    warnings: list[str]


def list_accessibility_locations(
    db: Session,
    *,
    limit: int = 20,
    offset: int = 0,
    query: str | None = None,
    data_status: str | None = None,
) -> AccessibilityLocationsListResponse:
    """Return paginated accessibility records from PostgreSQL."""
    stmt = select(AccessibilityInfo)
    count_stmt = select(func.count(AccessibilityInfo.id))

    if query:
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(AccessibilityInfo.location_name.ilike(pattern))
        count_stmt = count_stmt.where(AccessibilityInfo.location_name.ilike(pattern))

    if data_status:
        stmt = stmt.where(AccessibilityInfo.data_status == data_status)
        count_stmt = count_stmt.where(AccessibilityInfo.data_status == data_status)

    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(AccessibilityInfo.location_name.asc())
        .offset(offset)
        .limit(limit)
    ).all()

    return AccessibilityLocationsListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[AccessibilityLocationResponse.model_validate(r) for r in rows],
    )


def get_accessibility_location(
    db: Session, location_id: UUID
) -> AccessibilityInfo | None:
    return db.scalar(
        select(AccessibilityInfo).where(AccessibilityInfo.id == location_id)
    )


def update_accessibility_location(
    db: Session,
    record: AccessibilityInfo,
    payload: AccessibilityLocationUpdateRequest,
) -> AccessibilityInfo:
    if payload.location_name is not None:
        record.location_name = payload.location_name
    if "wheelchair_accessible" in payload.model_fields_set:
        record.wheelchair_accessible = payload.wheelchair_accessible
    if "step_free_access" in payload.model_fields_set:
        record.step_free_access = payload.step_free_access
    if "has_seating" in payload.model_fields_set:
        record.has_seating = payload.has_seating
    if "tactile_paving" in payload.model_fields_set:
        record.tactile_paving = payload.tactile_paving
    if "source_name" in payload.model_fields_set:
        record.source_name = payload.source_name
    if "notes" in payload.model_fields_set:
        record.notes = payload.notes

    record.data_status = payload.data_status
    if payload.data_status == "verified":
        record.last_verified_at = datetime.now(timezone.utc)

    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def assess_accessibility(
    db: Session,
    payload: AccessibilityAssessRequest,
) -> AccessibilityAssessResponse:
    """Deterministically evaluate accessibility suitability using verified data only."""
    record: AccessibilityInfo | None = None
    if payload.location_id is not None:
        record = get_accessibility_location(db, payload.location_id)
    elif payload.location_name:
        record = db.scalar(
            select(AccessibilityInfo)
            .where(AccessibilityInfo.location_name.ilike(f"%{payload.location_name}%"))
            .limit(1)
        )

    is_verified = record is not None and record.data_status == "verified"
    verification_status = (
        normalize_data_status(record.data_status) if record is not None else "unknown"
    )

    warnings: list[str] = []

    wc_val = record.wheelchair_accessible if record else None
    sf_val = record.step_free_access if record else None
    seat_val = record.has_seating if record else None
    tactile_val = record.tactile_paving if record else None

    wc_status = _tri_state_label(wc_val, is_verified=is_verified)
    sf_status = _tri_state_label(sf_val, is_verified=is_verified)
    seat_status = _tri_state_label(seat_val, is_verified=is_verified)
    tactile_status = _tri_state_label(tactile_val, is_verified=is_verified)

    if wc_status == "unknown":
        warnings.append("Wheelchair accessibility has not been verified.")
    elif wc_status == "inaccessible":
        warnings.append("Location is verified as not wheelchair accessible.")

    if sf_status == "unknown":
        warnings.append("Step-free access information is unavailable.")
    elif sf_status == "inaccessible":
        warnings.append("Location is verified as not step-free (stairs or steps present).")

    if payload.minimize_walking and payload.walking_distance_m is None:
        warnings.append("Walking distance is unknown.")

    if seat_status == "unknown":
        warnings.append("Seating availability has not been confirmed.")
    elif seat_status == "inaccessible":
        warnings.append("Seating is verified as unavailable at this location.")

    if tactile_status == "unknown":
        warnings.append("Tactile paving information is unavailable.")
    elif tactile_status == "inaccessible":
        warnings.append("Tactile paving is verified as absent at this location.")

    criteria = [
        AccessibilityCriteriaItem(
            criterion="wheelchair",
            required=payload.wheelchair_required,
            status=wc_status,  # type: ignore[arg-type]
            verified=is_verified and wc_val is not None,
        ),
        AccessibilityCriteriaItem(
            criterion="step_free",
            required=payload.avoid_stairs,
            status=sf_status,  # type: ignore[arg-type]
            verified=is_verified and sf_val is not None,
        ),
        AccessibilityCriteriaItem(
            criterion="seating",
            required=payload.require_seating,
            status=seat_status,  # type: ignore[arg-type]
            verified=is_verified and seat_val is not None,
        ),
        AccessibilityCriteriaItem(
            criterion="tactile_paving",
            required=payload.tactile_paving_required,
            status=tactile_status,  # type: ignore[arg-type]
            verified=is_verified and tactile_val is not None,
        ),
        AccessibilityCriteriaItem(
            criterion="walking_distance",
            required=payload.minimize_walking,
            status="accessible"
            if payload.walking_distance_m is not None
            else "unknown",
            verified=payload.walking_distance_m is not None,
        ),
    ]

    # Never treat unknown as suitable or unsuitable
    required_items = [c for c in criteria if c.required]
    if any(c.status == "inaccessible" for c in required_items):
        result = "unsuitable_based_on_verified_data"
        message = (
            "One or more required accessibility criteria are verified as "
            "unavailable or unsuitable at this location."
        )
    elif (
        record is None
        or not is_verified
        or any(c.status == "unknown" for c in required_items)
    ):
        result = "insufficient_information"
        message = (
            "Insufficient verified accessibility data to confirm whether "
            "requirements are met."
        )
    else:
        result = "suitable_based_on_verified_data"
        message = (
            "Requested accessibility criteria are supported based on verified "
            "location records."
        )

    return AccessibilityAssessResponse(
        result=result,  # type: ignore[arg-type]
        verification_status=verification_status,  # type: ignore[arg-type]
        location=(
            AccessibilityLocationResponse.model_validate(record)
            if record is not None
            else None
        ),
        criteria=criteria,
        warnings=warnings,
        message=message,
    )


def evaluate_accessibility(
    db: Session,
    *,
    origin_name: str,
    destination_name: str,
    wheelchair_requested: bool,
    avoid_stairs_requested: bool,
    minimize_walking_requested: bool,
) -> AccessibilityEvaluation:
    """Assess origin and destination accessibility for journey planning honestly."""
    warnings: list[str] = []

    try:
        origin_rec = db.scalar(
            select(AccessibilityInfo)
            .where(AccessibilityInfo.location_name.ilike(f"%{origin_name}%"))
            .limit(1)
        )
        dest_rec = db.scalar(
            select(AccessibilityInfo)
            .where(AccessibilityInfo.location_name.ilike(f"%{destination_name}%"))
            .limit(1)
        )
    except SQLAlchemyError:
        origin_rec = None
        dest_rec = None
        warnings.append(
            "Accessibility records could not be queried; status is unknown."
        )

    if origin_rec is None and dest_rec is None:
        if wheelchair_requested:
            warnings.append("Wheelchair accessibility has not been verified.")
        if avoid_stairs_requested:
            warnings.append("Step-free access information is unavailable.")
        if minimize_walking_requested:
            warnings.append("Walking distance is unknown.")
        if wheelchair_requested or avoid_stairs_requested:
            warnings.append(
                "OSRM road-driving routes are not verified wheelchair-friendly paths."
            )
        return AccessibilityEvaluation(
            verification_status="unknown",
            assessment_result="insufficient_information",
            wheelchair_accessible=None,
            step_free_access=None,
            has_seating=None,
            tactile_paving=None,
            notes=(
                "No verified accessibility record exists for origin or "
                "destination in the database."
            ),
            warnings=warnings,
        )

    records = [r for r in (origin_rec, dest_rec) if r is not None]
    both_present = origin_rec is not None and dest_rec is not None
    all_verified = both_present and all(r.data_status == "verified" for r in records)

    def combine_verified(attr: str) -> bool | None:
        vals = [getattr(r, attr) for r in records if r.data_status == "verified"]
        if any(v is False for v in vals):
            return False
        if both_present and all_verified and all(v is True for v in vals) and len(vals) == 2:
            return True
        return None

    wc_combined = combine_verified("wheelchair_accessible")
    sf_combined = combine_verified("step_free_access")
    seat_combined = combine_verified("has_seating")
    tactile_combined = combine_verified("tactile_paving")

    verification_status = "verified" if all_verified else "unverified"

    unsuitable = (wheelchair_requested and wc_combined is False) or (
        avoid_stairs_requested and sf_combined is False
    )
    missing_required = (
        (wheelchair_requested and wc_combined is None)
        or (avoid_stairs_requested and sf_combined is None)
        or minimize_walking_requested
    )

    if unsuitable:
        assessment_result = "unsuitable_based_on_verified_data"
    elif not all_verified or missing_required:
        assessment_result = "insufficient_information"
    else:
        assessment_result = "suitable_based_on_verified_data"

    if wc_combined is False:
        warnings.append("One or more endpoints are verified as NOT wheelchair accessible.")
    elif wheelchair_requested and wc_combined is None:
        warnings.append("Wheelchair accessibility has not been verified.")

    if sf_combined is False:
        warnings.append("One or more endpoints are verified as NOT step-free.")
    elif avoid_stairs_requested and sf_combined is None:
        warnings.append("Step-free access information is unavailable.")

    if minimize_walking_requested:
        warnings.append("Walking distance is unknown.")

    if seat_combined is None:
        warnings.append("Seating availability has not been confirmed.")
    if tactile_combined is None:
        warnings.append("Tactile paving information is unavailable.")

    if wheelchair_requested or avoid_stairs_requested:
        warnings.append(
            "Origin and destination accessibility does not prove the entire "
            "journey or road route is wheelchair accessible."
        )

    return AccessibilityEvaluation(
        verification_status=verification_status,
        assessment_result=assessment_result,
        wheelchair_accessible=wc_combined,
        step_free_access=sf_combined,
        has_seating=seat_combined,
        tactile_paving=tactile_combined,
        notes=(
            "Evaluated from PostgreSQL accessibility records; road segments "
            "remain unverified for step-free travel."
        ),
        warnings=warnings,
    )
