import csv
from datetime import date, datetime, time, timezone
from decimal import Decimal, InvalidOperation
import io
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import (
    TRANSIT_DATA_STATUS_VALUES,
    TransitFare,
    TransitRoute,
    TransitRouteStop,
    TransitSchedule,
    TransitStop,
    TransportAgency,
    TransportDataSource,
)
from app.schemas import (
    TransitDatasetType,
    TransitImportReport,
    TransitImportsStatusResponse,
    TransitRowIssue,
)

EXPECTED_COLUMNS: dict[TransitDatasetType, list[str]] = {
    "agencies": ["name", "agency_type", "contact_information", "website"],
    "stops": [
        "external_id",
        "name",
        "latitude",
        "longitude",
        "locality",
        "landmark",
        "wheelchair_boarding_status",
        "data_status",
        "source_name",
        "last_verified_at",
    ],
    "routes": [
        "external_id",
        "agency_name",
        "route_number",
        "route_name",
        "transport_mode",
        "direction",
        "origin_stop_external_id",
        "destination_stop_external_id",
        "data_status",
        "source_name",
        "last_verified_at",
    ],
    "route_stops": [
        "route_external_id",
        "stop_external_id",
        "stop_sequence",
        "estimated_distance_from_previous",
    ],
    "schedules": [
        "route_external_id",
        "direction",
        "first_departure",
        "last_departure",
        "frequency_minutes",
        "operating_days",
        "effective_from",
        "effective_until",
        "data_status",
        "source_name",
        "last_verified_at",
    ],
    "fares": [
        "agency_name",
        "route_external_id",
        "fare_type",
        "minimum_distance",
        "maximum_distance",
        "adult_fare",
        "child_fare",
        "concession_type",
        "effective_from",
        "effective_until",
        "data_status",
        "source_name",
        "last_verified_at",
    ],
}

ALLOWED_MODES = {
    "city_bus",
    "regional_bus",
    "rail",
    "auto_rickshaw",
    "shared_auto",
    "other",
}
ALLOWED_WHEELCHAIR_STATUSES = {"accessible", "inaccessible", "unknown"}

_RECENT_REPORTS: list[TransitImportReport] = []


class CsvUploadError(Exception):
    """Raised when an uploaded CSV file is malformed, oversized, or wrong type."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


def _clean_cell(val: str | None) -> str | None:
    if val is None:
        return None
    stripped = val.strip()
    return stripped if stripped != "" else None


def _parse_float(val: str | None) -> float | None:
    cleaned = _clean_cell(val)
    if cleaned is None:
        return None
    return float(cleaned)


def _parse_int(val: str | None) -> int | None:
    cleaned = _clean_cell(val)
    if cleaned is None:
        return None
    return int(cleaned)


def _parse_decimal(val: str | None) -> Decimal | None:
    cleaned = _clean_cell(val)
    if cleaned is None:
        return None
    return Decimal(cleaned)


def _parse_date(val: str | None) -> date | None:
    cleaned = _clean_cell(val)
    if cleaned is None:
        return None
    return date.fromisoformat(cleaned)


def _parse_time(val: str | None) -> time | None:
    cleaned = _clean_cell(val)
    if cleaned is None:
        return None
    return time.fromisoformat(cleaned)


def _parse_datetime(val: str | None) -> datetime | None:
    cleaned = _clean_cell(val)
    if cleaned is None:
        return None
    dt = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


async def read_csv_upload(
    file: UploadFile,
    *,
    max_size_bytes: int,
) -> tuple[list[str], list[dict[str, str]]]:
    raw_name = file.filename or ""
    if Path(raw_name).suffix.lower() != ".csv":
        raise CsvUploadError("Only .csv files are supported.", status_code=415)

    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(65536)
        if not chunk:
            break
        total += len(chunk)
        if total > max_size_bytes:
            raise CsvUploadError(
                f"CSV file exceeds maximum allowed size of {max_size_bytes} bytes.",
                status_code=413,
            )
        chunks.append(chunk)

    if total == 0:
        raise CsvUploadError("Uploaded CSV file is empty.", status_code=400)

    try:
        text = b"".join(chunks).decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvUploadError("CSV file must be UTF-8 encoded.", status_code=400) from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise CsvUploadError("CSV header row is missing.", status_code=400)

    headers = [h.strip() for h in reader.fieldnames if h is not None]
    rows = [
        { (k.strip() if k else ""): (v or "") for k, v in row.items() }
        for row in reader
    ]
    return headers, rows


def _resolve_source(
    db: Session,
    *,
    row_source_name: str | None,
    row_source_id: str | None,
    default_source_id: UUID | None,
) -> TransportDataSource | None:
    if row_source_id:
        try:
            uid = UUID(row_source_id)
        except ValueError:
            return None
        return db.scalar(
            select(TransportDataSource).where(TransportDataSource.id == uid)
        )
    if row_source_name:
        return db.scalar(
            select(TransportDataSource).where(
                TransportDataSource.source_name == row_source_name
            )
        )
    if default_source_id is not None:
        return db.scalar(
            select(TransportDataSource).where(
                TransportDataSource.id == default_source_id
            )
        )
    return None


def _validate_and_prepare(
    db: Session,
    *,
    dataset_type: TransitDatasetType,
    dataset_name: str,
    headers: list[str],
    rows: list[dict[str, str]],
    default_source_id: UUID | None = None,
) -> tuple[TransitImportReport, list[Any]]:
    now = datetime.now(timezone.utc)
    errors: list[TransitRowIssue] = []
    duplicates: list[TransitRowIssue] = []
    warnings: list[str] = []
    prepared_models: list[Any] = []

    expected = EXPECTED_COLUMNS[dataset_type]
    missing_cols = [c for c in expected if c not in headers]
    if missing_cols:
        errors.append(
            TransitRowIssue(
                row_number=1,
                field=",".join(missing_cols),
                message=f"Missing required CSV columns: {', '.join(missing_cols)}.",
            )
        )
        return (
            TransitImportReport(
                dataset_name=dataset_name,
                dataset_type=dataset_type,
                source=None,
                source_id=default_source_id,
                validation_timestamp=now,
                total_records=len(rows),
                valid_records=0,
                invalid_records=len(rows),
                warnings=warnings,
                duplicate_candidates=duplicates,
                errors=errors,
                import_status="dry_run_failed",
                imported_records=0,
                skipped_records=0,
                rejected_records=len(rows),
            ),
            [],
        )

    if len(rows) == 0:
        warnings.append("CSV contains headers only (0 data records).")

    seen_keys: set[tuple[Any, ...]] = set()
    seen_route_seqs: set[tuple[UUID, int]] = set()
    resolved_source_name: str | None = None
    resolved_source_id: UUID | None = default_source_id

    for idx, row in enumerate(rows, start=2):
        row_errors: list[TransitRowIssue] = []

        # Helper to record error
        def add_err(field: str, msg: str) -> None:
            row_errors.append(TransitRowIssue(row_number=idx, field=field, message=msg))

        # Provenance check for datasets requiring source_id
        source_obj: TransportDataSource | None = None
        if dataset_type in ("stops", "routes", "schedules", "fares"):
            raw_src_id = _clean_cell(row.get("source_id"))
            if raw_src_id:
                try:
                    UUID(raw_src_id)
                except ValueError:
                    add_err("source_id", f"Invalid UUID format: '{raw_src_id}'.")
            src_name = _clean_cell(row.get("source_name"))
            source_obj = _resolve_source(
                db,
                row_source_name=src_name,
                row_source_id=raw_src_id,
                default_source_id=default_source_id,
            )
            if source_obj is None:
                add_err(
                    "source_name",
                    "Missing or unrecognised TransportDataSource provenance.",
                )
            else:
                resolved_source_name = source_obj.source_name
                resolved_source_id = source_obj.id

        # Parse common status + last_verified_at where applicable
        data_status = _clean_cell(row.get("data_status"))
        last_verified_dt: datetime | None = None
        if dataset_type in ("stops", "routes", "schedules", "fares"):
            default_st = (
                "unavailable" if dataset_type in ("schedules", "fares") else "unverified"
            )
            data_status = data_status or default_st
            if data_status not in TRANSIT_DATA_STATUS_VALUES:
                add_err(
                    "data_status",
                    f"Invalid verification status '{data_status}'.",
                )
            try:
                last_verified_dt = _parse_datetime(row.get("last_verified_at"))
            except ValueError:
                add_err(
                    "last_verified_at",
                    "Invalid ISO datetime format.",
                )
            if data_status == "verified" and last_verified_dt is None:
                warnings.append(
                    f"Row {idx}: marked 'verified' without last_verified_at timestamp."
                )

        if dataset_type == "agencies":
            name = _clean_cell(row.get("name"))
            agency_type = _clean_cell(row.get("agency_type"))
            if not name:
                add_err("name", "Agency name is required.")
            if not agency_type:
                add_err("agency_type", "Agency type is required.")

            if not row_errors and name and agency_type:
                key = ("agency", name.lower())
                existing = db.scalar(
                    select(TransportAgency).where(
                        func.lower(TransportAgency.name) == name.lower()
                    )
                )
                if key in seen_keys or existing is not None:
                    duplicates.append(
                        TransitRowIssue(
                            row_number=idx,
                            field="name",
                            message=f"Duplicate agency '{name}'.",
                        )
                    )
                else:
                    seen_keys.add(key)
                    prepared_models.append(
                        TransportAgency(
                            name=name,
                            agency_type=agency_type,
                            contact_information=_clean_cell(
                                row.get("contact_information")
                            ),
                            website=_clean_cell(row.get("website")),
                        )
                    )

        elif dataset_type == "stops":
            name = _clean_cell(row.get("name"))
            ext_id = _clean_cell(row.get("external_id"))
            wc_status = (
                _clean_cell(row.get("wheelchair_boarding_status")) or "unknown"
            )
            if not name:
                add_err("name", "Stop name is required.")
            if wc_status not in ALLOWED_WHEELCHAIR_STATUSES:
                add_err(
                    "wheelchair_boarding_status",
                    f"Invalid wheelchair_boarding_status '{wc_status}'.",
                )

            lat: float | None = None
            lon: float | None = None
            try:
                lat = _parse_float(row.get("latitude"))
            except ValueError:
                add_err("latitude", "Latitude must be numeric.")
            try:
                lon = _parse_float(row.get("longitude"))
            except ValueError:
                add_err("longitude", "Longitude must be numeric.")

            if (lat is None) != (lon is None):
                add_err("latitude", "Provide both latitude and longitude or leave both NULL.")
            if lat is not None and not (-90.0 <= lat <= 90.0):
                add_err("latitude", "Latitude must be between -90 and 90.")
            if lon is not None and not (-180.0 <= lon <= 180.0):
                add_err("longitude", "Longitude must be between -180 and 180.")

            if not row_errors and name and source_obj and data_status:
                dup_found = False
                if ext_id:
                    key = ("stop_ext", ext_id)
                    existing = db.scalar(
                        select(TransitStop).where(TransitStop.external_id == ext_id)
                    )
                    if key in seen_keys or existing is not None:
                        duplicates.append(
                            TransitRowIssue(
                                row_number=idx,
                                field="external_id",
                                message=f"Duplicate stop external_id '{ext_id}'.",
                            )
                        )
                        dup_found = True
                    else:
                        seen_keys.add(key)

                if not dup_found:
                    prepared_models.append(
                        TransitStop(
                            external_id=ext_id,
                            name=name,
                            latitude=lat,
                            longitude=lon,
                            locality=_clean_cell(row.get("locality")),
                            landmark=_clean_cell(row.get("landmark")),
                            wheelchair_boarding_status=wc_status,
                            data_status=data_status,
                            source_id=source_obj.id,
                            last_verified_at=last_verified_dt,
                        )
                    )

        elif dataset_type == "routes":
            agency_name = _clean_cell(row.get("agency_name"))
            route_name = _clean_cell(row.get("route_name"))
            mode = _clean_cell(row.get("transport_mode"))
            ext_id = _clean_cell(row.get("external_id"))
            orig_ext = _clean_cell(row.get("origin_stop_external_id"))
            dest_ext = _clean_cell(row.get("destination_stop_external_id"))

            if not agency_name:
                add_err("agency_name", "agency_name is required.")
            if not route_name:
                add_err("route_name", "route_name is required.")
            if not mode or mode not in ALLOWED_MODES:
                add_err("transport_mode", f"Invalid transport_mode '{mode}'.")

            agency = (
                db.scalar(
                    select(TransportAgency).where(
                        TransportAgency.name == agency_name
                    )
                )
                if agency_name
                else None
            )
            if agency_name and agency is None:
                add_err("agency_name", f"Referenced agency '{agency_name}' not found.")

            orig_stop = (
                db.scalar(
                    select(TransitStop).where(TransitStop.external_id == orig_ext)
                )
                if orig_ext
                else None
            )
            if orig_ext and orig_stop is None:
                add_err(
                    "origin_stop_external_id",
                    f"Referenced origin stop '{orig_ext}' not found.",
                )

            dest_stop = (
                db.scalar(
                    select(TransitStop).where(TransitStop.external_id == dest_ext)
                )
                if dest_ext
                else None
            )
            if dest_ext and dest_stop is None:
                add_err(
                    "destination_stop_external_id",
                    f"Referenced destination stop '{dest_ext}' not found.",
                )

            if not row_errors and agency and route_name and mode and source_obj and data_status:
                dup_found = False
                if ext_id:
                    key = ("route_ext", agency.id, ext_id)
                    existing = db.scalar(
                        select(TransitRoute).where(
                            TransitRoute.agency_id == agency.id,
                            TransitRoute.external_id == ext_id,
                        )
                    )
                    if key in seen_keys or existing is not None:
                        duplicates.append(
                            TransitRowIssue(
                                row_number=idx,
                                field="external_id",
                                message=f"Duplicate route '{ext_id}' for agency '{agency.name}'.",
                            )
                        )
                        dup_found = True
                    else:
                        seen_keys.add(key)

                if not dup_found:
                    prepared_models.append(
                        TransitRoute(
                            external_id=ext_id,
                            agency_id=agency.id,
                            route_number=_clean_cell(row.get("route_number")),
                            route_name=route_name,
                            transport_mode=mode,
                            direction=_clean_cell(row.get("direction")),
                            origin_stop_id=orig_stop.id if orig_stop else None,
                            destination_stop_id=dest_stop.id if dest_stop else None,
                            data_status=data_status,
                            source_id=source_obj.id,
                            last_verified_at=last_verified_dt,
                        )
                    )

        elif dataset_type == "route_stops":
            route_ext = _clean_cell(row.get("route_external_id"))
            stop_ext = _clean_cell(row.get("stop_external_id"))
            seq: int | None = None
            dist: float | None = None

            if not route_ext:
                add_err("route_external_id", "route_external_id is required.")
            if not stop_ext:
                add_err("stop_external_id", "stop_external_id is required.")

            try:
                seq = _parse_int(row.get("stop_sequence"))
                if seq is None or seq < 1:
                    add_err("stop_sequence", "stop_sequence must be an integer >= 1.")
            except ValueError:
                add_err("stop_sequence", "stop_sequence must be a valid integer.")

            try:
                dist = _parse_float(row.get("estimated_distance_from_previous"))
                if dist is not None and dist < 0:
                    add_err("estimated_distance_from_previous", "Distance cannot be negative.")
            except ValueError:
                add_err("estimated_distance_from_previous", "Distance must be numeric.")

            route_obj = (
                db.scalar(
                    select(TransitRoute).where(TransitRoute.external_id == route_ext)
                )
                if route_ext
                else None
            )
            if route_ext and route_obj is None:
                add_err("route_external_id", f"Referenced route '{route_ext}' not found.")

            stop_obj = (
                db.scalar(
                    select(TransitStop).where(TransitStop.external_id == stop_ext)
                )
                if stop_ext
                else None
            )
            if stop_ext and stop_obj is None:
                add_err("stop_external_id", f"Referenced stop '{stop_ext}' not found.")

            if not row_errors and route_obj and stop_obj and seq is not None:
                seq_key = (route_obj.id, seq)
                existing_seq = db.scalar(
                    select(TransitRouteStop).where(
                        TransitRouteStop.route_id == route_obj.id,
                        TransitRouteStop.stop_sequence == seq,
                    )
                )
                if seq_key in seen_route_seqs or existing_seq is not None:
                    add_err(
                        "stop_sequence",
                        f"Duplicate stop_sequence {seq} for route '{route_ext}'.",
                    )
                    duplicates.append(
                        TransitRowIssue(
                            row_number=idx,
                            field="stop_sequence",
                            message=f"Duplicate route-stop sequence ({route_ext}, {seq}).",
                        )
                    )
                else:
                    seen_route_seqs.add(seq_key)
                    prepared_models.append(
                        TransitRouteStop(
                            route_id=route_obj.id,
                            stop_id=stop_obj.id,
                            stop_sequence=seq,
                            estimated_distance_from_previous=dist,
                        )
                    )

        elif dataset_type == "schedules":
            route_ext = _clean_cell(row.get("route_external_id"))
            if not route_ext:
                add_err("route_external_id", "route_external_id is required.")

            route_obj = (
                db.scalar(
                    select(TransitRoute).where(TransitRoute.external_id == route_ext)
                )
                if route_ext
                else None
            )
            if route_ext and route_obj is None:
                add_err("route_external_id", f"Referenced route '{route_ext}' not found.")

            first_dep = last_dep = None
            freq: int | None = None
            eff_from = eff_until = None
            try:
                first_dep = _parse_time(row.get("first_departure"))
            except ValueError:
                add_err("first_departure", "Invalid time format (use HH:MM or HH:MM:SS).")
            try:
                last_dep = _parse_time(row.get("last_departure"))
            except ValueError:
                add_err("last_departure", "Invalid time format (use HH:MM or HH:MM:SS).")
            if first_dep and last_dep and last_dep < first_dep:
                add_err("last_departure", "last_departure cannot be earlier than first_departure.")

            try:
                freq = _parse_int(row.get("frequency_minutes"))
                if freq is not None and freq <= 0:
                    add_err("frequency_minutes", "frequency_minutes must be > 0.")
            except ValueError:
                add_err("frequency_minutes", "frequency_minutes must be an integer.")

            try:
                eff_from = _parse_date(row.get("effective_from"))
            except ValueError:
                add_err("effective_from", "Invalid date format (use YYYY-MM-DD).")
            try:
                eff_until = _parse_date(row.get("effective_until"))
            except ValueError:
                add_err("effective_until", "Invalid date format (use YYYY-MM-DD).")
            if eff_from and eff_until and eff_until < eff_from:
                add_err("effective_until", "effective_until cannot precede effective_from.")

            if not row_errors and route_obj and source_obj and data_status:
                prepared_models.append(
                    TransitSchedule(
                        route_id=route_obj.id,
                        direction=_clean_cell(row.get("direction")),
                        first_departure=first_dep,
                        last_departure=last_dep,
                        frequency_minutes=freq,
                        operating_days=_clean_cell(row.get("operating_days")),
                        effective_from=eff_from,
                        effective_until=eff_until,
                        data_status=data_status,
                        source_id=source_obj.id,
                        last_verified_at=last_verified_dt,
                    )
                )

        elif dataset_type == "fares":
            agency_name = _clean_cell(row.get("agency_name"))
            route_ext = _clean_cell(row.get("route_external_id"))
            fare_type = _clean_cell(row.get("fare_type"))
            if not agency_name:
                add_err("agency_name", "agency_name is required.")
            if not fare_type:
                add_err("fare_type", "fare_type is required.")

            agency = (
                db.scalar(
                    select(TransportAgency).where(
                        TransportAgency.name == agency_name
                    )
                )
                if agency_name
                else None
            )
            if agency_name and agency is None:
                add_err("agency_name", f"Referenced agency '{agency_name}' not found.")

            route_obj = (
                db.scalar(
                    select(TransitRoute).where(TransitRoute.external_id == route_ext)
                )
                if route_ext
                else None
            )
            if route_ext and route_obj is None:
                add_err("route_external_id", f"Referenced route '{route_ext}' not found.")

            min_d = max_d = None
            adult_f = child_f = None
            eff_from = eff_until = None
            try:
                min_d = _parse_float(row.get("minimum_distance"))
                if min_d is not None and min_d < 0:
                    add_err("minimum_distance", "minimum_distance cannot be negative.")
            except ValueError:
                add_err("minimum_distance", "minimum_distance must be numeric.")
            try:
                max_d = _parse_float(row.get("maximum_distance"))
                if max_d is not None and max_d < 0:
                    add_err("maximum_distance", "maximum_distance cannot be negative.")
            except ValueError:
                add_err("maximum_distance", "maximum_distance must be numeric.")
            if min_d is not None and max_d is not None and max_d < min_d:
                add_err("maximum_distance", "maximum_distance cannot be less than minimum_distance.")

            try:
                adult_f = _parse_decimal(row.get("adult_fare"))
                if adult_f is not None and adult_f < 0:
                    add_err("adult_fare", "adult_fare cannot be negative.")
            except InvalidOperation:
                add_err("adult_fare", "adult_fare must be a valid decimal.")
            try:
                child_f = _parse_decimal(row.get("child_fare"))
                if child_f is not None and child_f < 0:
                    add_err("child_fare", "child_fare cannot be negative.")
            except InvalidOperation:
                add_err("child_fare", "child_fare must be a valid decimal.")

            try:
                eff_from = _parse_date(row.get("effective_from"))
            except ValueError:
                add_err("effective_from", "Invalid date format (use YYYY-MM-DD).")
            try:
                eff_until = _parse_date(row.get("effective_until"))
            except ValueError:
                add_err("effective_until", "Invalid date format (use YYYY-MM-DD).")
            if eff_from and eff_until and eff_until < eff_from:
                add_err("effective_until", "effective_until cannot precede effective_from.")

            if not row_errors and agency and fare_type and source_obj and data_status:
                prepared_models.append(
                    TransitFare(
                        agency_id=agency.id,
                        route_id=route_obj.id if route_obj else None,
                        fare_type=fare_type,
                        minimum_distance=min_d,
                        maximum_distance=max_d,
                        adult_fare=adult_f,
                        child_fare=child_f,
                        concession_type=_clean_cell(row.get("concession_type")),
                        effective_from=eff_from,
                        effective_until=eff_until,
                        data_status=data_status,
                        source_id=source_obj.id,
                        last_verified_at=last_verified_dt,
                    )
                )

        errors.extend(row_errors)

    valid_count = len(prepared_models)
    invalid_count = len(rows) - valid_count - len(duplicates)
    if invalid_count < 0:
        invalid_count = len(errors)

    report = TransitImportReport(
        dataset_name=dataset_name,
        dataset_type=dataset_type,
        source=resolved_source_name,
        source_id=resolved_source_id,
        validation_timestamp=now,
        total_records=len(rows),
        valid_records=valid_count,
        invalid_records=max(0, invalid_count),
        warnings=warnings,
        duplicate_candidates=duplicates,
        errors=errors,
        import_status="dry_run_passed" if not errors else "dry_run_failed",
        imported_records=0,
        skipped_records=len(duplicates),
        rejected_records=max(0, invalid_count),
    )
    return report, prepared_models


async def dry_run_validate_csv(
    db: Session,
    *,
    dataset_type: TransitDatasetType,
    file: UploadFile,
    dataset_name: str | None = None,
    default_source_id: UUID | None = None,
    max_size_bytes: int,
) -> TransitImportReport:
    """Validate CSV without writing anything to PostgreSQL."""
    headers, rows = await read_csv_upload(file, max_size_bytes=max_size_bytes)
    report, _ = _validate_and_prepare(
        db,
        dataset_type=dataset_type,
        dataset_name=dataset_name or (file.filename or f"{dataset_type}.csv"),
        headers=headers,
        rows=rows,
        default_source_id=default_source_id,
    )
    _record_recent_report(report)
    return report


async def safe_import_csv(
    db: Session,
    *,
    dataset_type: TransitDatasetType,
    file: UploadFile,
    dataset_name: str | None = None,
    default_source_id: UUID | None = None,
    max_size_bytes: int,
) -> TransitImportReport:
    """Import only validated, non-duplicate records inside a single transaction."""
    headers, rows = await read_csv_upload(file, max_size_bytes=max_size_bytes)
    report, prepared_models = _validate_and_prepare(
        db,
        dataset_type=dataset_type,
        dataset_name=dataset_name or (file.filename or f"{dataset_type}.csv"),
        headers=headers,
        rows=rows,
        default_source_id=default_source_id,
    )

    if report.errors:
        report.import_status = "failed_rolled_back"
        _record_recent_report(report)
        return report

    try:
        for model in prepared_models:
            db.add(model)
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        report.import_status = "failed_rolled_back"
        report.errors.append(
            TransitRowIssue(
                row_number=0,
                field=None,
                message=f"Database transaction rolled back ({exc.__class__.__name__}).",
            )
        )
        _record_recent_report(report)
        return report

    report.imported_records = len(prepared_models)
    report.import_status = (
        "completed_with_skips" if report.skipped_records > 0 else "imported"
    )
    _record_recent_report(report)
    return report


def _record_recent_report(report: TransitImportReport) -> None:
    _RECENT_REPORTS.insert(0, report)
    if len(_RECENT_REPORTS) > 20:
        del _RECENT_REPORTS[20:]


def get_imports_status(db: Session) -> TransitImportsStatusResponse:
    counts = {
        "transport_data_sources": db.scalar(select(func.count(TransportDataSource.id))) or 0,
        "transport_agencies": db.scalar(select(func.count(TransportAgency.id))) or 0,
        "transit_stops": db.scalar(select(func.count(TransitStop.id))) or 0,
        "transit_routes": db.scalar(select(func.count(TransitRoute.id))) or 0,
        "transit_route_stops": db.scalar(select(func.count(TransitRouteStop.id))) or 0,
        "transit_schedules": db.scalar(select(func.count(TransitSchedule.id))) or 0,
        "transit_fares": db.scalar(select(func.count(TransitFare.id))) or 0,
    }
    return TransitImportsStatusResponse(
        status="active",
        auth_mode="X-Admin-Token (development interim; migrate to RBAC before production)",
        table_counts=counts,
        recent_reports=list(_RECENT_REPORTS),
    )
