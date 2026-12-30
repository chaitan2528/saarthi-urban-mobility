from decimal import Decimal
from uuid import uuid4

from pydantic import ValidationError
import pytest
from sqlalchemy import CheckConstraint, UniqueConstraint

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
    TransitFareCreate,
    TransitRouteCreate,
    TransitRouteStopCreate,
    TransitScheduleCreate,
    TransitStopCreate,
    TransportAgencyCreate,
    TransportDataSourceCreate,
)


def test_model_relationships_and_provenance_foreign_keys():
    source = TransportDataSource(
        id=uuid4(),
        source_name="Synthetic Audit Source",
        source_type="field_survey",
        verification_status="unverified",
    )
    agency = TransportAgency(
        id=uuid4(),
        name="Synthetic Transit Operator",
        agency_type="city_bus",
    )
    stop_a = TransitStop(
        id=uuid4(),
        name="Synthetic Stop A",
        latitude=None,
        longitude=None,
        wheelchair_boarding_status="unknown",
        data_status="unverified",
        source_id=source.id,
        source=source,
    )
    stop_b = TransitStop(
        id=uuid4(),
        name="Synthetic Stop B",
        latitude=19.87,
        longitude=75.34,
        wheelchair_boarding_status="unknown",
        data_status="estimated",
        source_id=source.id,
        source=source,
    )
    route = TransitRoute(
        id=uuid4(),
        agency_id=agency.id,
        agency=agency,
        route_number="S-1",
        route_name="Synthetic Route 1",
        transport_mode="city_bus",
        origin_stop_id=stop_a.id,
        destination_stop_id=stop_b.id,
        data_status="unverified",
        source_id=source.id,
        source=source,
    )
    route_stop = TransitRouteStop(
        id=uuid4(),
        route_id=route.id,
        route=route,
        stop_id=stop_a.id,
        stop=stop_a,
        stop_sequence=1,
        estimated_distance_from_previous=None,
    )
    schedule = TransitSchedule(
        id=uuid4(),
        route_id=route.id,
        route=route,
        first_departure=None,
        last_departure=None,
        frequency_minutes=None,
        data_status="unavailable",
        source_id=source.id,
        source=source,
    )
    fare = TransitFare(
        id=uuid4(),
        agency_id=agency.id,
        agency=agency,
        route_id=None,
        fare_type="distance_band",
        adult_fare=None,
        child_fare=None,
        data_status="unavailable",
        source_id=source.id,
        source=source,
    )

    assert route.agency is agency
    assert route_stop in route.route_stops
    assert schedule in route.schedules
    assert fare in agency.fares
    assert stop_a in source.stops

    # Provenance foreign keys must be non-nullable on all core transit tables
    for model_cls in (TransitStop, TransitRoute, TransitSchedule, TransitFare):
        col = model_cls.__table__.c.source_id
        assert col.nullable is False
        fk = next(iter(col.foreign_keys))
        assert fk.column.table.name == "transport_data_sources"
        assert fk.ondelete == "RESTRICT"


def test_missing_data_preserved_as_null():
    source_id = uuid4()
    agency_id = uuid4()
    route_id = uuid4()

    stop = TransitStopCreate(
        name="Synthetic Stop Without Coords",
        source_id=source_id,
    )
    assert stop.latitude is None
    assert stop.longitude is None
    assert stop.wheelchair_boarding_status == "unknown"

    schedule = TransitScheduleCreate(
        route_id=route_id,
        source_id=source_id,
    )
    assert schedule.first_departure is None
    assert schedule.last_departure is None
    assert schedule.frequency_minutes is None
    assert schedule.data_status == "unavailable"

    fare = TransitFareCreate(
        agency_id=agency_id,
        fare_type="flat",
        source_id=source_id,
    )
    assert fare.adult_fare is None
    assert fare.child_fare is None
    assert fare.data_status == "unavailable"


def test_required_fields_and_invalid_coordinates_rejected():
    source_id = uuid4()

    with pytest.raises(ValidationError):
        TransitStopCreate(name="Missing Source")  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        TransitStopCreate(
            name="Bad Lat",
            latitude=95.0,
            longitude=75.3,
            source_id=source_id,
        )

    with pytest.raises(ValidationError):
        TransitStopCreate(
            name="Bad Lon",
            latitude=19.8,
            longitude=-190.0,
            source_id=source_id,
        )

    with pytest.raises(ValidationError):
        TransitStopCreate(
            name="Partial Coords",
            latitude=19.8,
            longitude=None,
            source_id=source_id,
        )

    with pytest.raises(ValidationError):
        TransportAgencyCreate(name="X", agency_type="city_bus")


def test_duplicate_route_stop_sequence_constraint_and_validation():
    uq_names = {
        c.name
        for c in TransitRouteStop.__table__.constraints
        if isinstance(c, UniqueConstraint)
    }
    assert "uq_transit_route_stops_route_seq" in uq_names

    uq = next(
        c
        for c in TransitRouteStop.__table__.constraints
        if isinstance(c, UniqueConstraint)
        and c.name == "uq_transit_route_stops_route_seq"
    )
    assert [col.name for col in uq.columns] == ["route_id", "stop_sequence"]

    with pytest.raises(ValidationError):
        TransitRouteStopCreate(
            route_id=uuid4(),
            stop_id=uuid4(),
            stop_sequence=0,
        )


def test_verification_status_validation():
    source_id = uuid4()
    agency_id = uuid4()

    for valid_status in TRANSIT_DATA_STATUS_VALUES:
        src = TransportDataSourceCreate(
            source_name="Audit Source",
            source_type="official_agency",
            verification_status=valid_status,  # type: ignore[arg-type]
        )
        assert src.verification_status == valid_status

    with pytest.raises(ValidationError):
        TransportDataSourceCreate(
            source_name="Bad Status Source",
            source_type="official_agency",
            verification_status="live_gps",  # type: ignore[arg-type]
        )

    with pytest.raises(ValidationError):
        TransitRouteCreate(
            agency_id=agency_id,
            route_name="Synthetic Route",
            transport_mode="city_bus",
            data_status="fabricated",  # type: ignore[arg-type]
            source_id=source_id,
        )

    with pytest.raises(ValidationError):
        TransitFareCreate(
            agency_id=agency_id,
            fare_type="flat",
            adult_fare=Decimal("-10.00"),
            source_id=source_id,
        )

    # Confirm DB-level CHECK constraints exist for data_status / verification_status
    for model_cls in (
        TransportDataSource,
        TransitStop,
        TransitRoute,
        TransitSchedule,
        TransitFare,
    ):
        checks = [
            c
            for c in model_cls.__table__.constraints
            if isinstance(c, CheckConstraint)
        ]
        assert any("status" in (c.name or "") for c in checks)
