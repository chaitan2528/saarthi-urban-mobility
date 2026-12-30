from math import asin, cos, radians, sin, sqrt
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    TransitFare,
    TransitRoute,
    TransitRouteStop,
    TransitSchedule,
    TransitStop,
    TransportAgency,
    TransportDataSource,
)
from app.schemas import (
    NearbyTransitStopItem,
    NearbyTransitStopsResponse,
    TransitDataQualityInfo,
    TransportDataSourceResponse,
    TransitDataStatusType,
    TransitFareCreate,
    TransitFareResponse,
    TransitFareUpdate,
    TransitRouteCreate,
    TransitRouteDetailResponse,
    TransitRouteFaresResponse,
    TransitRouteSchedulesResponse,
    TransitRoutesListResponse,
    TransitRouteStopAttachRequest,
    TransitRouteStopItemResponse,
    TransitRouteStopsResponse,
    TransitRouteStopUpdate,
    TransitRouteSummaryResponse,
    TransitRouteUpdate,
    TransitScheduleCreate,
    TransitScheduleResponse,
    TransitScheduleUpdate,
    TransitStopCreate,
    TransitStopResponse,
    TransitStopsListResponse,
    TransitStopUpdate,
    TransportAgenciesListResponse,
    TransportAgencyCreate,
    TransportAgencyResponse,
    TransportDataSourceCreate,
    WheelchairBoardingType,
)

ALLOWED_TRANSPORT_MODES = {
    "city_bus",
    "regional_bus",
    "rail",
    "auto_rickshaw",
    "shared_auto",
    "other",
}


class TransportNotFoundError(Exception):
    """Raised when a requested transport entity does not exist."""


class TransportConflictError(Exception):
    """Raised when an operation would violate uniqueness or overwrite existing data."""


class TransportValidationError(Exception):
    """Raised when domain validation fails for transport records."""


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6371.0
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = (
        sin(d_lat / 2) ** 2
        + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    )
    return 2 * earth_radius_km * asin(sqrt(a))


def _to_source_response(src: TransportDataSource) -> TransportDataSourceResponse:
    return TransportDataSourceResponse(
        id=src.id,
        source_name=src.source_name,
        source_url=src.source_url,
        source_type=src.source_type,
        retrieved_at=src.retrieved_at,
        published_at=src.published_at,
        verification_status=src.verification_status,  # type: ignore[arg-type]
        notes=src.notes,
    )


def _to_quality_info(
    data_status: str,
    last_verified_at,
    source: TransportDataSource,
) -> TransitDataQualityInfo:
    return TransitDataQualityInfo(
        data_status=data_status,  # type: ignore[arg-type]
        is_verified=data_status == "verified",
        is_estimated=data_status == "estimated",
        is_outdated=data_status == "outdated",
        is_unavailable=data_status == "unavailable",
        last_verified_at=last_verified_at,
        source=_to_source_response(source),
    )


def _to_agency_response(agency: TransportAgency) -> TransportAgencyResponse:
    return TransportAgencyResponse(
        id=agency.id,
        name=agency.name,
        agency_type=agency.agency_type,
        contact_information=agency.contact_information,
        website=agency.website,
        created_at=agency.created_at,
    )


def _to_stop_response(stop: TransitStop) -> TransitStopResponse:
    return TransitStopResponse(
        id=stop.id,
        external_id=stop.external_id,
        name=stop.name,
        latitude=stop.latitude,
        longitude=stop.longitude,
        has_coordinates=stop.latitude is not None and stop.longitude is not None,
        locality=stop.locality,
        landmark=stop.landmark,
        wheelchair_boarding_status=stop.wheelchair_boarding_status,  # type: ignore[arg-type]
        data_quality=_to_quality_info(stop.data_status, stop.last_verified_at, stop.source),
        created_at=stop.created_at,
    )


def _to_route_summary(route: TransitRoute) -> TransitRouteSummaryResponse:
    return TransitRouteSummaryResponse(
        id=route.id,
        external_id=route.external_id,
        agency_id=route.agency_id,
        agency_name=route.agency.name,
        route_number=route.route_number,
        route_name=route.route_name,
        transport_mode=route.transport_mode,
        direction=route.direction,
        origin_stop_id=route.origin_stop_id,
        origin_stop_name=route.origin_stop.name if route.origin_stop else None,
        destination_stop_id=route.destination_stop_id,
        destination_stop_name=route.destination_stop.name if route.destination_stop else None,
        data_quality=_to_quality_info(route.data_status, route.last_verified_at, route.source),
        created_at=route.created_at,
    )


def _to_schedule_response(sched: TransitSchedule) -> TransitScheduleResponse:
    return TransitScheduleResponse(
        id=sched.id,
        route_id=sched.route_id,
        direction=sched.direction,
        first_departure=sched.first_departure,
        last_departure=sched.last_departure,
        frequency_minutes=sched.frequency_minutes,
        operating_days=sched.operating_days,
        effective_from=sched.effective_from,
        effective_until=sched.effective_until,
        data_quality=_to_quality_info(sched.data_status, sched.last_verified_at, sched.source),
        created_at=sched.created_at,
    )


def _to_fare_response(fare: TransitFare) -> TransitFareResponse:
    return TransitFareResponse(
        id=fare.id,
        agency_id=fare.agency_id,
        route_id=fare.route_id,
        scope="route_specific" if fare.route_id is not None else "agency_general",
        fare_type=fare.fare_type,
        minimum_distance=fare.minimum_distance,
        maximum_distance=fare.maximum_distance,
        adult_fare=fare.adult_fare,
        child_fare=fare.child_fare,
        concession_type=fare.concession_type,
        effective_from=fare.effective_from,
        effective_until=fare.effective_until,
        data_quality=_to_quality_info(fare.data_status, fare.last_verified_at, fare.source),
        created_at=fare.created_at,
    )


# ---------------------------------------------------------------------------
# Public Read Services
# ---------------------------------------------------------------------------


def list_agencies(
    db: Session,
    *,
    search: str | None = None,
    agency_type: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> TransportAgenciesListResponse:
    filters = []
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(TransportAgency.name.ilike(pattern))
    if agency_type:
        filters.append(TransportAgency.agency_type == agency_type.strip())

    count_stmt = select(func.count(TransportAgency.id)).where(*filters)
    total = db.scalar(count_stmt) or 0

    stmt = (
        select(TransportAgency)
        .where(*filters)
        .order_by(TransportAgency.name.asc())
        .limit(limit)
        .offset(offset)
    )
    rows = db.scalars(stmt).all()
    return TransportAgenciesListResponse(
        total=total,
        limit=limit,
        offset=offset,
        agencies=[_to_agency_response(row) for row in rows],
    )


def list_routes(
    db: Session,
    *,
    route_number: str | None = None,
    route_name: str | None = None,
    agency: str | None = None,
    transport_mode: str | None = None,
    data_status: TransitDataStatusType | None = None,
    limit: int = 20,
    offset: int = 0,
) -> TransitRoutesListResponse:
    filters = []
    joined_agency = False
    if route_number:
        filters.append(TransitRoute.route_number.ilike(f"%{route_number.strip()}%"))
    if route_name:
        filters.append(TransitRoute.route_name.ilike(f"%{route_name.strip()}%"))
    if transport_mode:
        filters.append(TransitRoute.transport_mode == transport_mode.strip())
    if data_status:
        filters.append(TransitRoute.data_status == data_status)
    if agency:
        agency_val = agency.strip()
        try:
            agency_uuid = UUID(agency_val)
            filters.append(TransitRoute.agency_id == agency_uuid)
        except ValueError:
            joined_agency = True
            filters.append(TransportAgency.name.ilike(f"%{agency_val}%"))

    count_stmt = select(func.count(TransitRoute.id))
    if joined_agency:
        count_stmt = count_stmt.join(TransitRoute.agency)
    total = db.scalar(count_stmt.where(*filters)) or 0

    stmt = select(TransitRoute).options(
        joinedload(TransitRoute.agency),
        joinedload(TransitRoute.source),
        joinedload(TransitRoute.origin_stop).joinedload(TransitStop.source),
        joinedload(TransitRoute.destination_stop).joinedload(TransitStop.source),
    )
    if joined_agency:
        stmt = stmt.join(TransitRoute.agency)
    stmt = (
        stmt.where(*filters)
        .order_by(TransitRoute.route_number.asc().nulls_last(), TransitRoute.route_name.asc())
        .limit(limit)
        .offset(offset)
    )
    rows = db.scalars(stmt).unique().all()
    return TransitRoutesListResponse(
        total=total,
        limit=limit,
        offset=offset,
        routes=[_to_route_summary(r) for r in rows],
    )


def _get_route_or_404(db: Session, route_id: UUID) -> TransitRoute:
    stmt = (
        select(TransitRoute)
        .options(
            joinedload(TransitRoute.agency),
            joinedload(TransitRoute.source),
            joinedload(TransitRoute.origin_stop).joinedload(TransitStop.source),
            joinedload(TransitRoute.destination_stop).joinedload(TransitStop.source),
        )
        .where(TransitRoute.id == route_id)
    )
    route = db.scalar(stmt)
    if route is None:
        raise TransportNotFoundError(f"Transit route '{route_id}' not found.")
    return route


def get_route_detail(db: Session, route_id: UUID) -> TransitRouteDetailResponse:
    route = _get_route_or_404(db, route_id)
    stop_count = db.scalar(
        select(func.count(TransitRouteStop.id)).where(TransitRouteStop.route_id == route_id)
    ) or 0
    schedule_count = db.scalar(
        select(func.count(TransitSchedule.id)).where(TransitSchedule.route_id == route_id)
    ) or 0
    fare_count = db.scalar(
        select(func.count(TransitFare.id)).where(
            or_(
                TransitFare.route_id == route_id,
                (TransitFare.agency_id == route.agency_id) & (TransitFare.route_id.is_(None)),
            )
        )
    ) or 0
    return TransitRouteDetailResponse(
        route=_to_route_summary(route),
        agency=_to_agency_response(route.agency),
        origin_stop=_to_stop_response(route.origin_stop) if route.origin_stop else None,
        destination_stop=_to_stop_response(route.destination_stop) if route.destination_stop else None,
        stop_count=stop_count,
        schedule_count=schedule_count,
        fare_count=fare_count,
    )


def get_route_stops(db: Session, route_id: UUID) -> TransitRouteStopsResponse:
    route = _get_route_or_404(db, route_id)
    stmt = (
        select(TransitRouteStop)
        .options(joinedload(TransitRouteStop.stop).joinedload(TransitStop.source))
        .where(TransitRouteStop.route_id == route_id)
        .order_by(TransitRouteStop.stop_sequence.asc())
    )
    rows = db.scalars(stmt).all()
    items = [
        TransitRouteStopItemResponse(
            id=rs.id,
            route_id=rs.route_id,
            stop_sequence=rs.stop_sequence,
            estimated_distance_from_previous=rs.estimated_distance_from_previous,
            stop=_to_stop_response(rs.stop),
        )
        for rs in rows
    ]
    return TransitRouteStopsResponse(
        route_id=route.id,
        route_number=route.route_number,
        route_name=route.route_name,
        total_stops=len(items),
        stops=items,
    )


def list_stops(
    db: Session,
    *,
    name: str | None = None,
    locality: str | None = None,
    data_status: TransitDataStatusType | None = None,
    wheelchair_boarding_status: WheelchairBoardingType | None = None,
    has_coordinates: bool | None = None,
    limit: int = 20,
    offset: int = 0,
) -> TransitStopsListResponse:
    filters = []
    if name:
        filters.append(TransitStop.name.ilike(f"%{name.strip()}%"))
    if locality:
        filters.append(TransitStop.locality.ilike(f"%{locality.strip()}%"))
    if data_status:
        filters.append(TransitStop.data_status == data_status)
    if wheelchair_boarding_status:
        filters.append(TransitStop.wheelchair_boarding_status == wheelchair_boarding_status)
    if has_coordinates is True:
        filters.append(TransitStop.latitude.is_not(None) & TransitStop.longitude.is_not(None))
    elif has_coordinates is False:
        filters.append(TransitStop.latitude.is_(None) | TransitStop.longitude.is_(None))

    total = db.scalar(select(func.count(TransitStop.id)).where(*filters)) or 0
    stmt = (
        select(TransitStop)
        .options(joinedload(TransitStop.source))
        .where(*filters)
        .order_by(TransitStop.name.asc())
        .limit(limit)
        .offset(offset)
    )
    rows = db.scalars(stmt).all()
    return TransitStopsListResponse(
        total=total,
        limit=limit,
        offset=offset,
        stops=[_to_stop_response(s) for s in rows],
    )


def get_stop_detail(db: Session, stop_id: UUID) -> TransitStopResponse:
    stmt = (
        select(TransitStop)
        .options(joinedload(TransitStop.source))
        .where(TransitStop.id == stop_id)
    )
    stop = db.scalar(stmt)
    if stop is None:
        raise TransportNotFoundError(f"Transit stop '{stop_id}' not found.")
    return _to_stop_response(stop)


def find_nearby_stops(
    db: Session,
    *,
    latitude: float,
    longitude: float,
    radius_km: float = 2.0,
    limit: int = 20,
) -> NearbyTransitStopsResponse:
    excluded_missing = (
        db.scalar(
            select(func.count(TransitStop.id)).where(
                TransitStop.latitude.is_(None) | TransitStop.longitude.is_(None)
            )
        )
        or 0
    )

    stmt = (
        select(TransitStop)
        .options(joinedload(TransitStop.source))
        .where(TransitStop.latitude.is_not(None) & TransitStop.longitude.is_not(None))
    )
    candidates = db.scalars(stmt).all()

    matches: list[NearbyTransitStopItem] = []
    for stop in candidates:
        assert stop.latitude is not None and stop.longitude is not None
        dist = _haversine_km(latitude, longitude, stop.latitude, stop.longitude)
        if dist <= radius_km:
            matches.append(
                NearbyTransitStopItem(
                    stop=_to_stop_response(stop),
                    distance_km=round(dist, 3),
                )
            )

    matches.sort(key=lambda item: item.distance_km)
    limited = matches[:limit]
    return NearbyTransitStopsResponse(
        query_latitude=latitude,
        query_longitude=longitude,
        radius_km=radius_km,
        total_matches=len(matches),
        excluded_missing_coordinates_count=excluded_missing,
        stops=limited,
    )


def get_route_schedules(
    db: Session,
    *,
    route_id: UUID,
    data_status: TransitDataStatusType | None = None,
) -> TransitRouteSchedulesResponse:
    route = _get_route_or_404(db, route_id)
    filters = [TransitSchedule.route_id == route_id]
    if data_status:
        filters.append(TransitSchedule.data_status == data_status)
    stmt = (
        select(TransitSchedule)
        .options(joinedload(TransitSchedule.source))
        .where(*filters)
        .order_by(TransitSchedule.first_departure.asc().nulls_last())
    )
    rows = db.scalars(stmt).all()
    return TransitRouteSchedulesResponse(
        route_id=route.id,
        route_number=route.route_number,
        route_name=route.route_name,
        total_schedules=len(rows),
        schedules=[_to_schedule_response(s) for s in rows],
    )


def get_route_fares(
    db: Session,
    *,
    route_id: UUID,
    fare_type: str | None = None,
    concession_type: str | None = None,
    data_status: TransitDataStatusType | None = None,
) -> TransitRouteFaresResponse:
    route = _get_route_or_404(db, route_id)
    filters = [
        or_(
            TransitFare.route_id == route_id,
            (TransitFare.agency_id == route.agency_id) & (TransitFare.route_id.is_(None)),
        )
    ]
    if fare_type:
        filters.append(TransitFare.fare_type == fare_type.strip())
    if concession_type:
        filters.append(TransitFare.concession_type == concession_type.strip())
    if data_status:
        filters.append(TransitFare.data_status == data_status)

    stmt = (
        select(TransitFare)
        .options(joinedload(TransitFare.source))
        .where(*filters)
        .order_by(
            TransitFare.route_id.is_(None).asc(),
            TransitFare.minimum_distance.asc().nulls_last(),
        )
    )
    rows = db.scalars(stmt).all()
    return TransitRouteFaresResponse(
        route_id=route.id,
        route_number=route.route_number,
        route_name=route.route_name,
        agency_id=route.agency_id,
        agency_name=route.agency.name,
        total_fares=len(rows),
        fares=[_to_fare_response(f) for f in rows],
    )


# ---------------------------------------------------------------------------
# Admin Management Services
# ---------------------------------------------------------------------------


def _require_source(db: Session, source_id: UUID) -> TransportDataSource:
    src = db.scalar(select(TransportDataSource).where(TransportDataSource.id == source_id))
    if src is None:
        raise TransportNotFoundError(f"TransportDataSource '{source_id}' not found.")
    return src


def _require_agency(db: Session, agency_id: UUID) -> TransportAgency:
    agency = db.scalar(select(TransportAgency).where(TransportAgency.id == agency_id))
    if agency is None:
        raise TransportNotFoundError(f"TransportAgency '{agency_id}' not found.")
    return agency


def _require_stop(db: Session, stop_id: UUID) -> TransitStop:
    stop = db.scalar(
        select(TransitStop)
        .options(joinedload(TransitStop.source))
        .where(TransitStop.id == stop_id)
    )
    if stop is None:
        raise TransportNotFoundError(f"TransitStop '{stop_id}' not found.")
    return stop


def list_data_sources(db: Session, *, limit: int = 50, offset: int = 0) -> list[TransportDataSourceResponse]:
    rows = db.scalars(
        select(TransportDataSource)
        .order_by(TransportDataSource.retrieved_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [_to_source_response(r) for r in rows]


def create_data_source(db: Session, payload: TransportDataSourceCreate) -> TransportDataSourceResponse:
    existing = db.scalar(
        select(TransportDataSource).where(
            func.lower(TransportDataSource.source_name) == payload.source_name.strip().lower()
        )
    )
    if existing is not None:
        raise TransportConflictError(
            f"TransportDataSource '{payload.source_name}' already exists."
        )
    src = TransportDataSource(
        source_name=payload.source_name.strip(),
        source_url=payload.source_url,
        source_type=payload.source_type.strip(),
        published_at=payload.published_at,
        verification_status=payload.verification_status,
        notes=payload.notes,
    )
    db.add(src)
    db.commit()
    db.refresh(src)
    return _to_source_response(src)


def create_agency(db: Session, payload: TransportAgencyCreate) -> TransportAgencyResponse:
    existing = db.scalar(
        select(TransportAgency).where(
            func.lower(TransportAgency.name) == payload.name.strip().lower()
        )
    )
    if existing is not None:
        raise TransportConflictError(f"TransportAgency '{payload.name}' already exists.")
    agency = TransportAgency(
        name=payload.name.strip(),
        agency_type=payload.agency_type.strip(),
        contact_information=payload.contact_information,
        website=payload.website,
    )
    db.add(agency)
    db.commit()
    db.refresh(agency)
    return _to_agency_response(agency)


def create_stop(db: Session, payload: TransitStopCreate) -> TransitStopResponse:
    src = _require_source(db, payload.source_id)
    if payload.external_id:
        dup = db.scalar(
            select(TransitStop).where(TransitStop.external_id == payload.external_id.strip())
        )
        if dup is not None:
            raise TransportConflictError(
                f"TransitStop with external_id '{payload.external_id}' already exists."
            )
    stop = TransitStop(
        external_id=payload.external_id.strip() if payload.external_id else None,
        name=payload.name.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        locality=payload.locality,
        landmark=payload.landmark,
        wheelchair_boarding_status=payload.wheelchair_boarding_status,
        data_status=payload.data_status,
        source_id=src.id,
        last_verified_at=payload.last_verified_at,
    )
    db.add(stop)
    db.commit()
    db.refresh(stop)
    stop.source = src
    return _to_stop_response(stop)


def update_stop(db: Session, stop_id: UUID, payload: TransitStopUpdate) -> TransitStopResponse:
    stop = _require_stop(db, stop_id)
    if payload.source_id is not None:
        src = _require_source(db, payload.source_id)
        stop.source_id = src.id
        stop.source = src
    if payload.external_id is not None:
        ext = payload.external_id.strip()
        dup = db.scalar(
            select(TransitStop).where(
                (TransitStop.external_id == ext) & (TransitStop.id != stop_id)
            )
        )
        if dup is not None:
            raise TransportConflictError(
                f"TransitStop with external_id '{ext}' already exists."
            )
        stop.external_id = ext
    if payload.name is not None:
        stop.name = payload.name.strip()
    if payload.clear_coordinates:
        stop.latitude = None
        stop.longitude = None
    elif payload.latitude is not None and payload.longitude is not None:
        stop.latitude = payload.latitude
        stop.longitude = payload.longitude
    if payload.locality is not None:
        stop.locality = payload.locality
    if payload.landmark is not None:
        stop.landmark = payload.landmark
    if payload.wheelchair_boarding_status is not None:
        stop.wheelchair_boarding_status = payload.wheelchair_boarding_status
    if payload.data_status is not None:
        stop.data_status = payload.data_status
    if payload.last_verified_at is not None:
        stop.last_verified_at = payload.last_verified_at

    db.commit()
    db.refresh(stop)
    return _to_stop_response(stop)


def create_route(db: Session, payload: TransitRouteCreate) -> TransitRouteSummaryResponse:
    mode = payload.transport_mode.strip()
    if mode not in ALLOWED_TRANSPORT_MODES:
        raise TransportValidationError(
            f"Unsupported transport_mode '{mode}'. Allowed: {sorted(ALLOWED_TRANSPORT_MODES)}"
        )
    agency = _require_agency(db, payload.agency_id)
    src = _require_source(db, payload.source_id)

    origin_stop = _require_stop(db, payload.origin_stop_id) if payload.origin_stop_id else None
    dest_stop = (
        _require_stop(db, payload.destination_stop_id)
        if payload.destination_stop_id
        else None
    )

    if payload.external_id:
        ext = payload.external_id.strip()
        dup = db.scalar(
            select(TransitRoute).where(
                (TransitRoute.agency_id == agency.id) & (TransitRoute.external_id == ext)
            )
        )
        if dup is not None:
            raise TransportConflictError(
                f"TransitRoute with external_id '{ext}' already exists for this agency."
            )
    else:
        ext = None

    route = TransitRoute(
        external_id=ext,
        agency_id=agency.id,
        route_number=payload.route_number,
        route_name=payload.route_name.strip(),
        transport_mode=mode,
        direction=payload.direction,
        origin_stop_id=origin_stop.id if origin_stop else None,
        destination_stop_id=dest_stop.id if dest_stop else None,
        data_status=payload.data_status,
        source_id=src.id,
        last_verified_at=payload.last_verified_at,
    )
    db.add(route)
    db.commit()
    db.refresh(route)
    route.agency = agency
    route.source = src
    route.origin_stop = origin_stop
    route.destination_stop = dest_stop
    return _to_route_summary(route)


def update_route(
    db: Session, route_id: UUID, payload: TransitRouteUpdate
) -> TransitRouteSummaryResponse:
    route = _get_route_or_404(db, route_id)
    target_agency_id = payload.agency_id or route.agency_id
    if payload.agency_id is not None:
        route.agency = _require_agency(db, payload.agency_id)
        route.agency_id = route.agency.id
    if payload.source_id is not None:
        route.source = _require_source(db, payload.source_id)
        route.source_id = route.source.id
    if payload.transport_mode is not None:
        mode = payload.transport_mode.strip()
        if mode not in ALLOWED_TRANSPORT_MODES:
            raise TransportValidationError(
                f"Unsupported transport_mode '{mode}'."
            )
        route.transport_mode = mode
    if payload.external_id is not None:
        ext = payload.external_id.strip()
        dup = db.scalar(
            select(TransitRoute).where(
                (TransitRoute.agency_id == target_agency_id)
                & (TransitRoute.external_id == ext)
                & (TransitRoute.id != route_id)
            )
        )
        if dup is not None:
            raise TransportConflictError(
                f"TransitRoute with external_id '{ext}' already exists for this agency."
            )
        route.external_id = ext
    if payload.route_number is not None:
        route.route_number = payload.route_number
    if payload.route_name is not None:
        route.route_name = payload.route_name.strip()
    if payload.direction is not None:
        route.direction = payload.direction
    if payload.origin_stop_id is not None:
        stop = _require_stop(db, payload.origin_stop_id)
        route.origin_stop_id = stop.id
        route.origin_stop = stop
    if payload.destination_stop_id is not None:
        stop = _require_stop(db, payload.destination_stop_id)
        route.destination_stop_id = stop.id
        route.destination_stop = stop
    if payload.data_status is not None:
        route.data_status = payload.data_status
    if payload.last_verified_at is not None:
        route.last_verified_at = payload.last_verified_at

    db.commit()
    db.refresh(route)
    return _to_route_summary(route)


def add_route_stop(
    db: Session, route_id: UUID, payload: TransitRouteStopAttachRequest
) -> TransitRouteStopItemResponse:
    _get_route_or_404(db, route_id)
    stop = _require_stop(db, payload.stop_id)
    dup = db.scalar(
        select(TransitRouteStop).where(
            (TransitRouteStop.route_id == route_id)
            & (TransitRouteStop.stop_sequence == payload.stop_sequence)
        )
    )
    if dup is not None:
        raise TransportConflictError(
            f"stop_sequence {payload.stop_sequence} already exists on route '{route_id}'."
        )
    rs = TransitRouteStop(
        route_id=route_id,
        stop_id=stop.id,
        stop_sequence=payload.stop_sequence,
        estimated_distance_from_previous=payload.estimated_distance_from_previous,
    )
    db.add(rs)
    db.commit()
    db.refresh(rs)
    return TransitRouteStopItemResponse(
        id=rs.id,
        route_id=rs.route_id,
        stop_sequence=rs.stop_sequence,
        estimated_distance_from_previous=rs.estimated_distance_from_previous,
        stop=_to_stop_response(stop),
    )


def update_route_stop(
    db: Session, route_stop_id: UUID, payload: TransitRouteStopUpdate
) -> TransitRouteStopItemResponse:
    rs = db.scalar(
        select(TransitRouteStop)
        .options(joinedload(TransitRouteStop.stop).joinedload(TransitStop.source))
        .where(TransitRouteStop.id == route_stop_id)
    )
    if rs is None:
        raise TransportNotFoundError(f"TransitRouteStop '{route_stop_id}' not found.")

    if payload.stop_sequence is not None and payload.stop_sequence != rs.stop_sequence:
        dup = db.scalar(
            select(TransitRouteStop).where(
                (TransitRouteStop.route_id == rs.route_id)
                & (TransitRouteStop.stop_sequence == payload.stop_sequence)
                & (TransitRouteStop.id != route_stop_id)
            )
        )
        if dup is not None:
            raise TransportConflictError(
                f"stop_sequence {payload.stop_sequence} already exists on route '{rs.route_id}'."
            )
        rs.stop_sequence = payload.stop_sequence
    if payload.stop_id is not None:
        stop = _require_stop(db, payload.stop_id)
        rs.stop_id = stop.id
        rs.stop = stop
    if payload.estimated_distance_from_previous is not None:
        rs.estimated_distance_from_previous = payload.estimated_distance_from_previous

    db.commit()
    db.refresh(rs)
    return TransitRouteStopItemResponse(
        id=rs.id,
        route_id=rs.route_id,
        stop_sequence=rs.stop_sequence,
        estimated_distance_from_previous=rs.estimated_distance_from_previous,
        stop=_to_stop_response(rs.stop),
    )


def delete_route_stop(db: Session, route_stop_id: UUID) -> None:
    rs = db.scalar(select(TransitRouteStop).where(TransitRouteStop.id == route_stop_id))
    if rs is None:
        raise TransportNotFoundError(f"TransitRouteStop '{route_stop_id}' not found.")
    db.delete(rs)
    db.commit()


def create_schedule(db: Session, payload: TransitScheduleCreate) -> TransitScheduleResponse:
    _get_route_or_404(db, payload.route_id)
    src = _require_source(db, payload.source_id)
    if (
        payload.first_departure is not None
        and payload.last_departure is not None
        and payload.last_departure < payload.first_departure
    ):
        raise TransportValidationError("last_departure cannot be earlier than first_departure.")
    if (
        payload.effective_from is not None
        and payload.effective_until is not None
        and payload.effective_until < payload.effective_from
    ):
        raise TransportValidationError("effective_until cannot precede effective_from.")

    sched = TransitSchedule(
        route_id=payload.route_id,
        direction=payload.direction,
        first_departure=payload.first_departure,
        last_departure=payload.last_departure,
        frequency_minutes=payload.frequency_minutes,
        operating_days=payload.operating_days,
        effective_from=payload.effective_from,
        effective_until=payload.effective_until,
        data_status=payload.data_status,
        source_id=src.id,
        last_verified_at=payload.last_verified_at,
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)
    sched.source = src
    return _to_schedule_response(sched)


def update_schedule(
    db: Session, schedule_id: UUID, payload: TransitScheduleUpdate
) -> TransitScheduleResponse:
    sched = db.scalar(
        select(TransitSchedule)
        .options(joinedload(TransitSchedule.source))
        .where(TransitSchedule.id == schedule_id)
    )
    if sched is None:
        raise TransportNotFoundError(f"TransitSchedule '{schedule_id}' not found.")

    if payload.source_id is not None:
        src = _require_source(db, payload.source_id)
        sched.source_id = src.id
        sched.source = src

    first_dep = payload.first_departure if payload.first_departure is not None else sched.first_departure
    last_dep = payload.last_departure if payload.last_departure is not None else sched.last_departure
    if first_dep is not None and last_dep is not None and last_dep < first_dep:
        raise TransportValidationError("last_departure cannot be earlier than first_departure.")

    eff_from = payload.effective_from if payload.effective_from is not None else sched.effective_from
    eff_until = payload.effective_until if payload.effective_until is not None else sched.effective_until
    if eff_from is not None and eff_until is not None and eff_until < eff_from:
        raise TransportValidationError("effective_until cannot precede effective_from.")

    if payload.direction is not None:
        sched.direction = payload.direction
    if payload.first_departure is not None:
        sched.first_departure = payload.first_departure
    if payload.last_departure is not None:
        sched.last_departure = payload.last_departure
    if payload.frequency_minutes is not None:
        sched.frequency_minutes = payload.frequency_minutes
    if payload.operating_days is not None:
        sched.operating_days = payload.operating_days
    if payload.effective_from is not None:
        sched.effective_from = payload.effective_from
    if payload.effective_until is not None:
        sched.effective_until = payload.effective_until
    if payload.data_status is not None:
        sched.data_status = payload.data_status
    if payload.last_verified_at is not None:
        sched.last_verified_at = payload.last_verified_at

    db.commit()
    db.refresh(sched)
    return _to_schedule_response(sched)


def delete_schedule(db: Session, schedule_id: UUID) -> None:
    sched = db.scalar(select(TransitSchedule).where(TransitSchedule.id == schedule_id))
    if sched is None:
        raise TransportNotFoundError(f"TransitSchedule '{schedule_id}' not found.")
    db.delete(sched)
    db.commit()


def create_fare(db: Session, payload: TransitFareCreate) -> TransitFareResponse:
    _require_agency(db, payload.agency_id)
    if payload.route_id is not None:
        _get_route_or_404(db, payload.route_id)
    src = _require_source(db, payload.source_id)

    if (
        payload.minimum_distance is not None
        and payload.maximum_distance is not None
        and payload.maximum_distance < payload.minimum_distance
    ):
        raise TransportValidationError("maximum_distance cannot be less than minimum_distance.")
    if (
        payload.effective_from is not None
        and payload.effective_until is not None
        and payload.effective_until < payload.effective_from
    ):
        raise TransportValidationError("effective_until cannot precede effective_from.")

    fare = TransitFare(
        agency_id=payload.agency_id,
        route_id=payload.route_id,
        fare_type=payload.fare_type.strip(),
        minimum_distance=payload.minimum_distance,
        maximum_distance=payload.maximum_distance,
        adult_fare=payload.adult_fare,
        child_fare=payload.child_fare,
        concession_type=payload.concession_type,
        effective_from=payload.effective_from,
        effective_until=payload.effective_until,
        data_status=payload.data_status,
        source_id=src.id,
        last_verified_at=payload.last_verified_at,
    )
    db.add(fare)
    db.commit()
    db.refresh(fare)
    fare.source = src
    return _to_fare_response(fare)


def update_fare(db: Session, fare_id: UUID, payload: TransitFareUpdate) -> TransitFareResponse:
    fare = db.scalar(
        select(TransitFare)
        .options(joinedload(TransitFare.source))
        .where(TransitFare.id == fare_id)
    )
    if fare is None:
        raise TransportNotFoundError(f"TransitFare '{fare_id}' not found.")

    if payload.source_id is not None:
        src = _require_source(db, payload.source_id)
        fare.source_id = src.id
        fare.source = src
    if payload.route_id is not None:
        _get_route_or_404(db, payload.route_id)
        fare.route_id = payload.route_id

    min_d = payload.minimum_distance if payload.minimum_distance is not None else fare.minimum_distance
    max_d = payload.maximum_distance if payload.maximum_distance is not None else fare.maximum_distance
    if min_d is not None and max_d is not None and max_d < min_d:
        raise TransportValidationError("maximum_distance cannot be less than minimum_distance.")

    eff_from = payload.effective_from if payload.effective_from is not None else fare.effective_from
    eff_until = payload.effective_until if payload.effective_until is not None else fare.effective_until
    if eff_from is not None and eff_until is not None and eff_until < eff_from:
        raise TransportValidationError("effective_until cannot precede effective_from.")

    if payload.fare_type is not None:
        fare.fare_type = payload.fare_type.strip()
    if payload.minimum_distance is not None:
        fare.minimum_distance = payload.minimum_distance
    if payload.maximum_distance is not None:
        fare.maximum_distance = payload.maximum_distance
    if payload.adult_fare is not None:
        fare.adult_fare = payload.adult_fare
    if payload.child_fare is not None:
        fare.child_fare = payload.child_fare
    if payload.concession_type is not None:
        fare.concession_type = payload.concession_type
    if payload.effective_from is not None:
        fare.effective_from = payload.effective_from
    if payload.effective_until is not None:
        fare.effective_until = payload.effective_until
    if payload.data_status is not None:
        fare.data_status = payload.data_status
    if payload.last_verified_at is not None:
        fare.last_verified_at = payload.last_verified_at

    db.commit()
    db.refresh(fare)
    return _to_fare_response(fare)


def delete_fare(db: Session, fare_id: UUID) -> None:
    fare = db.scalar(select(TransitFare).where(TransitFare.id == fare_id))
    if fare is None:
        raise TransportNotFoundError(f"TransitFare '{fare_id}' not found.")
    db.delete(fare)
    db.commit()
