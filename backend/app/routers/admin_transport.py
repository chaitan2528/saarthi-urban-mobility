from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db, get_settings
from app.routers.accessibility import require_admin_token
from app.schemas import (
    TransitDatasetType,
    TransitFareCreate,
    TransitFareResponse,
    TransitFareUpdate,
    TransitImportReport,
    TransitImportsStatusResponse,
    TransitRouteCreate,
    TransitRouteStopAttachRequest,
    TransitRouteStopItemResponse,
    TransitRouteStopUpdate,
    TransitRouteSummaryResponse,
    TransitRouteUpdate,
    TransitScheduleCreate,
    TransitScheduleResponse,
    TransitScheduleUpdate,
    TransitStopCreate,
    TransitStopResponse,
    TransitStopUpdate,
    TransportAgencyCreate,
    TransportAgencyResponse,
    TransportDataSourceCreate,
    TransportDataSourceResponse,
)
from app.services.transit_ingestion_service import (
    CsvUploadError,
    dry_run_validate_csv,
    get_imports_status,
    safe_import_csv,
)
from app.services.transport_service import (
    TransportConflictError,
    TransportNotFoundError,
    TransportValidationError,
    add_route_stop,
    create_agency,
    create_data_source,
    create_fare,
    create_route,
    create_schedule,
    create_stop,
    delete_fare,
    delete_route_stop,
    delete_schedule,
    list_data_sources,
    update_fare,
    update_route,
    update_route_stop,
    update_schedule,
    update_stop,
)

router = APIRouter(
    prefix="/api/v1/admin/transport",
    tags=["Admin Transport Ingestion"],
    dependencies=[Depends(require_admin_token)],
)


@router.post("/validate", response_model=TransitImportReport)
async def validate_transport_csv(
    dataset_type: TransitDatasetType = Form(...),
    file: UploadFile = File(...),
    dataset_name: str | None = Form(default=None),
    default_source_id: UUID | None = Form(default=None),
    db: Session = Depends(get_db),
) -> TransitImportReport:
    """Dry-run validate a public transport CSV upload without modifying PostgreSQL."""
    settings = get_settings()
    try:
        return await dry_run_validate_csv(
            db,
            dataset_type=dataset_type,
            file=file,
            dataset_name=dataset_name,
            default_source_id=default_source_id,
            max_size_bytes=settings.max_upload_size_bytes,
        )
    except CsvUploadError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post("/import", response_model=TransitImportReport)
async def import_transport_csv(
    dataset_type: TransitDatasetType = Form(...),
    file: UploadFile = File(...),
    dataset_name: str | None = Form(default=None),
    default_source_id: UUID | None = Form(default=None),
    db: Session = Depends(get_db),
) -> TransitImportReport:
    """Safely validate and transactionally import non-duplicate public transport CSV rows."""
    settings = get_settings()
    try:
        return await safe_import_csv(
            db,
            dataset_type=dataset_type,
            file=file,
            dataset_name=dataset_name,
            default_source_id=default_source_id,
            max_size_bytes=settings.max_upload_size_bytes,
        )
    except CsvUploadError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.get("/imports/status", response_model=TransitImportsStatusResponse)
def get_transport_imports_status(
    db: Session = Depends(get_db),
) -> TransitImportsStatusResponse:
    """Return current public transport table counts and recent in-process import reports."""
    return get_imports_status(db)


def _handle_domain_error(exc: Exception) -> HTTPException:
    if isinstance(exc, TransportNotFoundError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, TransportConflictError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, TransportValidationError):
        return HTTPException(status_code=422, detail=str(exc))
    return HTTPException(status_code=500, detail="Unexpected transport management error.")


@router.get("/sources", response_model=list[TransportDataSourceResponse])
def admin_list_data_sources(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[TransportDataSourceResponse]:
    """List registered transport data provenance sources."""
    return list_data_sources(db, limit=limit, offset=offset)


@router.post(
    "/sources",
    response_model=TransportDataSourceResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_data_source(
    payload: TransportDataSourceCreate,
    db: Session = Depends(get_db),
) -> TransportDataSourceResponse:
    """Register a new transport data provenance source."""
    try:
        return create_data_source(db, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.post(
    "/agencies",
    response_model=TransportAgencyResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_agency(
    payload: TransportAgencyCreate,
    db: Session = Depends(get_db),
) -> TransportAgencyResponse:
    """Create a transport agency (rejects duplicate names)."""
    try:
        return create_agency(db, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.post(
    "/stops",
    response_model=TransitStopResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_stop(
    payload: TransitStopCreate,
    db: Session = Depends(get_db),
) -> TransitStopResponse:
    """Create a transit stop with explicit provenance."""
    try:
        return create_stop(db, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.put("/stops/{stop_id}", response_model=TransitStopResponse)
def admin_update_stop(
    stop_id: UUID,
    payload: TransitStopUpdate,
    db: Session = Depends(get_db),
) -> TransitStopResponse:
    """Update an existing transit stop."""
    try:
        return update_stop(db, stop_id, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.post(
    "/routes",
    response_model=TransitRouteSummaryResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_route(
    payload: TransitRouteCreate,
    db: Session = Depends(get_db),
) -> TransitRouteSummaryResponse:
    """Create a transit route with agency and provenance references."""
    try:
        return create_route(db, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.put("/routes/{route_id}", response_model=TransitRouteSummaryResponse)
def admin_update_route(
    route_id: UUID,
    payload: TransitRouteUpdate,
    db: Session = Depends(get_db),
) -> TransitRouteSummaryResponse:
    """Update an existing transit route."""
    try:
        return update_route(db, route_id, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.post(
    "/routes/{route_id}/stops",
    response_model=TransitRouteStopItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_add_route_stop(
    route_id: UUID,
    payload: TransitRouteStopAttachRequest,
    db: Session = Depends(get_db),
) -> TransitRouteStopItemResponse:
    """Attach a stop at a unique sequence number on a route."""
    try:
        return add_route_stop(db, route_id, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.put("/route-stops/{route_stop_id}", response_model=TransitRouteStopItemResponse)
def admin_update_route_stop(
    route_stop_id: UUID,
    payload: TransitRouteStopUpdate,
    db: Session = Depends(get_db),
) -> TransitRouteStopItemResponse:
    """Update a route-stop sequence entry."""
    try:
        return update_route_stop(db, route_stop_id, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.delete(
    "/route-stops/{route_stop_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def admin_delete_route_stop(
    route_stop_id: UUID,
    db: Session = Depends(get_db),
) -> None:
    """Remove a stop from a route sequence."""
    try:
        delete_route_stop(db, route_stop_id)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.post(
    "/schedules",
    response_model=TransitScheduleResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_schedule(
    payload: TransitScheduleCreate,
    db: Session = Depends(get_db),
) -> TransitScheduleResponse:
    """Create a timetable/headway record for a route."""
    try:
        return create_schedule(db, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.put("/schedules/{schedule_id}", response_model=TransitScheduleResponse)
def admin_update_schedule(
    schedule_id: UUID,
    payload: TransitScheduleUpdate,
    db: Session = Depends(get_db),
) -> TransitScheduleResponse:
    """Update a timetable/headway record."""
    try:
        return update_schedule(db, schedule_id, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.delete(
    "/schedules/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def admin_delete_schedule(
    schedule_id: UUID,
    db: Session = Depends(get_db),
) -> None:
    """Delete a schedule record."""
    try:
        delete_schedule(db, schedule_id)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.post(
    "/fares",
    response_model=TransitFareResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_fare(
    payload: TransitFareCreate,
    db: Session = Depends(get_db),
) -> TransitFareResponse:
    """Create a fare record for an agency or specific route."""
    try:
        return create_fare(db, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.put("/fares/{fare_id}", response_model=TransitFareResponse)
def admin_update_fare(
    fare_id: UUID,
    payload: TransitFareUpdate,
    db: Session = Depends(get_db),
) -> TransitFareResponse:
    """Update an existing fare record."""
    try:
        return update_fare(db, fare_id, payload)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc


@router.delete(
    "/fares/{fare_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def admin_delete_fare(
    fare_id: UUID,
    db: Session = Depends(get_db),
) -> None:
    """Delete a fare record."""
    try:
        delete_fare(db, fare_id)
    except (TransportNotFoundError, TransportConflictError, TransportValidationError) as exc:
        raise _handle_domain_error(exc) from exc
