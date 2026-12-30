from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import current_auth_dependency
from app.schemas import (
    NearbyTransitStopsResponse,
    TransitDataStatusType,
    TransitRouteDetailResponse,
    TransitRouteFaresResponse,
    TransitRouteSchedulesResponse,
    TransitRoutesListResponse,
    TransitRouteStopsResponse,
    TransitStopResponse,
    TransitStopsListResponse,
    TransportAgenciesListResponse,
    WheelchairBoardingType,
)
from app.services.transport_service import (
    TransportNotFoundError,
    find_nearby_stops,
    get_route_detail,
    get_route_fares,
    get_route_schedules,
    get_route_stops,
    get_stop_detail,
    list_agencies,
    list_routes,
    list_stops,
)

router = APIRouter(
    prefix="/api/v1/transport",
    tags=["Public Transport"],
    dependencies=[Depends(current_auth_dependency)],
)


@router.get("/agencies", response_model=TransportAgenciesListResponse)
def get_agencies(
    search: str | None = Query(default=None, max_length=120),
    agency_type: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> TransportAgenciesListResponse:
    """List public transport agencies with optional search and pagination."""
    return list_agencies(db, search=search, agency_type=agency_type, limit=limit, offset=offset)


@router.get("/routes", response_model=TransitRoutesListResponse)
def get_routes(
    route_number: str | None = Query(default=None, max_length=64),
    route_name: str | None = Query(default=None, max_length=160),
    agency: str | None = Query(default=None, max_length=160),
    transport_mode: str | None = Query(default=None, max_length=40),
    data_status: TransitDataStatusType | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> TransitRoutesListResponse:
    """Search and filter public transport routes with data quality metadata."""
    return list_routes(
        db,
        route_number=route_number,
        route_name=route_name,
        agency=agency,
        transport_mode=transport_mode,
        data_status=data_status,
        limit=limit,
        offset=offset,
    )


@router.get("/routes/{route_id}", response_model=TransitRouteDetailResponse)
def get_route(
    route_id: UUID,
    db: Session = Depends(get_db),
) -> TransitRouteDetailResponse:
    """Retrieve a single public transport route with agency, provenance, and summary counts."""
    try:
        return get_route_detail(db, route_id)
    except TransportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/routes/{route_id}/stops", response_model=TransitRouteStopsResponse)
def get_stops_for_route(
    route_id: UUID,
    db: Session = Depends(get_db),
) -> TransitRouteStopsResponse:
    """Retrieve ordered stops along a specific public transport route."""
    try:
        return get_route_stops(db, route_id)
    except TransportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/routes/{route_id}/schedules", response_model=TransitRouteSchedulesResponse)
def get_schedules_for_route(
    route_id: UUID,
    data_status: TransitDataStatusType | None = Query(default=None),
    db: Session = Depends(get_db),
) -> TransitRouteSchedulesResponse:
    """Retrieve timetable/headway records for a route with verification status."""
    try:
        return get_route_schedules(db, route_id=route_id, data_status=data_status)
    except TransportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/routes/{route_id}/fares", response_model=TransitRouteFaresResponse)
def get_fares_for_route(
    route_id: UUID,
    fare_type: str | None = Query(default=None, max_length=40),
    concession_type: str | None = Query(default=None, max_length=64),
    data_status: TransitDataStatusType | None = Query(default=None),
    db: Session = Depends(get_db),
) -> TransitRouteFaresResponse:
    """Retrieve route-specific and agency-general fare records for a route."""
    try:
        return get_route_fares(
            db,
            route_id=route_id,
            fare_type=fare_type,
            concession_type=concession_type,
            data_status=data_status,
        )
    except TransportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/stops/nearby", response_model=NearbyTransitStopsResponse)
def get_nearby_stops(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    radius_km: float = Query(default=2.0, gt=0.0, le=50.0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> NearbyTransitStopsResponse:
    """Find transit stops with verified/stored coordinates within a geographic radius."""
    return find_nearby_stops(
        db,
        latitude=latitude,
        longitude=longitude,
        radius_km=radius_km,
        limit=limit,
    )


@router.get("/stops", response_model=TransitStopsListResponse)
def get_stops(
    name: str | None = Query(default=None, max_length=160),
    locality: str | None = Query(default=None, max_length=120),
    data_status: TransitDataStatusType | None = Query(default=None),
    wheelchair_boarding_status: WheelchairBoardingType | None = Query(default=None),
    has_coordinates: bool | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> TransitStopsListResponse:
    """List and filter public transport stops with provenance and coordinate availability."""
    return list_stops(
        db,
        name=name,
        locality=locality,
        data_status=data_status,
        wheelchair_boarding_status=wheelchair_boarding_status,
        has_coordinates=has_coordinates,
        limit=limit,
        offset=offset,
    )


@router.get("/stops/{stop_id}", response_model=TransitStopResponse)
def get_stop(
    stop_id: UUID,
    db: Session = Depends(get_db),
) -> TransitStopResponse:
    """Retrieve a single public transport stop with provenance and data quality metadata."""
    try:
        return get_stop_detail(db, stop_id)
    except TransportNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
