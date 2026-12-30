from dataclasses import dataclass
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import AccessibilityInfo


@dataclass(frozen=True)
class AccessibilityEvaluation:
    verification_status: str  # "verified" | "partial" | "unverified" | "unknown"
    wheelchair_accessible: bool | None
    step_free_access: bool | None
    has_seating: bool | None
    notes: str
    warnings: list[str]


def evaluate_accessibility(
    db: Session,
    *,
    origin_name: str,
    destination_name: str,
    wheelchair_requested: bool,
    avoid_stairs_requested: bool,
    minimize_walking_requested: bool,
) -> AccessibilityEvaluation:
    """Look up recorded accessibility metadata in PostgreSQL without guessing."""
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
        if wheelchair_requested or avoid_stairs_requested:
            warnings.append(
                "Verified wheelchair and step-free accessibility data is "
                "unavailable for these locations. Do not assume road-routed "
                "paths are step-free or wheelchair accessible."
            )
        if minimize_walking_requested:
            warnings.append(
                "Walking-distance optimization is limited because pedestrian "
                "footpath and transit-stop data are not yet onboarded."
            )
        return AccessibilityEvaluation(
            verification_status="unknown",
            wheelchair_accessible=None,
            step_free_access=None,
            has_seating=None,
            notes=(
                "No verified accessibility record exists for origin or "
                "destination in the database."
            ),
            warnings=warnings,
        )

    wheelchair_vals = [
        r.wheelchair_accessible
        for r in (origin_rec, dest_rec)
        if r is not None
    ]
    step_free_vals = [
        r.step_free_access for r in (origin_rec, dest_rec) if r is not None
    ]
    seating_vals = [
        r.has_seating for r in (origin_rec, dest_rec) if r is not None
    ]

    wheelchair_combined = (
        all(v is True for v in wheelchair_vals)
        if len(wheelchair_vals) == 2 and all(v is not None for v in wheelchair_vals)
        else (False if any(v is False for v in wheelchair_vals) else None)
    )
    step_free_combined = (
        all(v is True for v in step_free_vals)
        if len(step_free_vals) == 2 and all(v is not None for v in step_free_vals)
        else (False if any(v is False for v in step_free_vals) else None)
    )
    seating_combined = (
        all(v is True for v in seating_vals)
        if len(seating_vals) == 2 and all(v is not None for v in seating_vals)
        else (False if any(v is False for v in seating_vals) else None)
    )

    statuses = {
        r.data_status for r in (origin_rec, dest_rec) if r is not None
    }
    if len(statuses) == 1 and "verified" in statuses and origin_rec and dest_rec:
        verification_status = "verified"
    else:
        verification_status = "unverified"
        if wheelchair_requested or avoid_stairs_requested:
            warnings.append(
                "Accessibility data is only partially recorded or unverified "
                "for one or both endpoints."
            )

    return AccessibilityEvaluation(
        verification_status=verification_status,
        wheelchair_accessible=wheelchair_combined,
        step_free_access=step_free_combined,
        has_seating=seating_combined,
        notes=(
            "Evaluated from available PostgreSQL accessibility records; "
            "missing fields remain unverified."
        ),
        warnings=warnings,
    )
