from datetime import datetime, time, timezone
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from app.database import SessionLocal, check_database_connection, get_db
from app.main import app
from app.models import (
    TransitFare,
    TransitRoute,
    TransitRouteStop,
    TransitSchedule,
    TransitStop,
    TransportAgency,
    TransportDataSource,
)
from app.services.transport_service import _haversine_km, list_routes

client = TestClient(app)


class InMemoryTransportDb:
    """In-memory SQLAlchemy Session stand-in for isolated Phase 6.4 API tests."""

    def __init__(self) -> None:
        self.sources: list[TransportDataSource] = []
        self.agencies: list[TransportAgency] = []
        self.stops: list[TransitStop] = []
        self.routes: list[TransitRoute] = []
        self.route_stops: list[TransitRouteStop] = []
        self.schedules: list[TransitSchedule] = []
        self.fares: list[TransitFare] = []

    def _bucket(self, cls):
        return {
            TransportDataSource: self.sources,
            TransportAgency: self.agencies,
            TransitStop: self.stops,
            TransitRoute: self.routes,
            TransitRouteStop: self.route_stops,
            TransitSchedule: self.schedules,
            TransitFare: self.fares,
        }[cls]

    def _entity_from_stmt(self, stmt):
        sql = str(stmt).lower()
        if "from transport_data_sources" in sql:
            return TransportDataSource
        if "from transport_agencies" in sql:
            return TransportAgency
        if "from transit_stops" in sql:
            return TransitStop
        if "from transit_routes" in sql:
            return TransitRoute
        if "from transit_route_stops" in sql:
            return TransitRouteStop
        if "from transit_schedules" in sql:
            return TransitSchedule
        if "from transit_fares" in sql:
            return TransitFare
        raise AssertionError(f"Unexpected SQL in InMemoryTransportDb: {sql}")

    def _filter_bucket(self, entity, stmt):
        bucket = list(self._bucket(entity))
        sql = str(stmt).lower()
        compiled = stmt.compile()
        params = compiled.params

        # Apply simple exact/ilike/null filters based on SQL clauses
        if entity is TransportAgency:
            for k, v in params.items():
                if "name" in k and isinstance(v, str):
                    if v.startswith("%") and v.endswith("%"):
                        needle = v.strip("%").lower()
                        bucket = [x for x in bucket if needle in x.name.lower()]
                    else:
                        bucket = [x for x in bucket if x.name.lower() == v.lower()]
                elif "agency_type" in k:
                    bucket = [x for x in bucket if x.agency_type == v]
                elif "id" in k:
                    bucket = [x for x in bucket if x.id == v]
        elif entity is TransportDataSource:
            for k, v in params.items():
                if "source_name" in k and isinstance(v, str):
                    bucket = [x for x in bucket if x.source_name.lower() == v.lower()]
                elif "id" in k:
                    bucket = [x for x in bucket if x.id == v]
        elif entity is TransitStop:
            if "latitude is not null" in sql and "longitude is not null" in sql:
                bucket = [x for x in bucket if x.latitude is not None and x.longitude is not None]
            elif "latitude is null" in sql or "longitude is null" in sql:
                bucket = [x for x in bucket if x.latitude is None or x.longitude is None]
            for k, v in params.items():
                if "name" in k and isinstance(v, str):
                    needle = v.strip("%").lower()
                    bucket = [x for x in bucket if needle in x.name.lower()]
                elif "locality" in k and isinstance(v, str):
                    needle = v.strip("%").lower()
                    bucket = [x for x in bucket if x.locality and needle in x.locality.lower()]
                elif "data_status" in k:
                    bucket = [x for x in bucket if x.data_status == v]
                elif "wheelchair_boarding_status" in k:
                    bucket = [x for x in bucket if x.wheelchair_boarding_status == v]
                elif "external_id" in k:
                    bucket = [x for x in bucket if x.external_id == v]
                elif "id" in k and "id_" in k:
                    if "!= :" in sql:
                        bucket = [x for x in bucket if x.id != v]
                    else:
                        bucket = [x for x in bucket if x.id == v]
        elif entity is TransitRoute:
            for k, v in params.items():
                if "route_number" in k and isinstance(v, str):
                    needle = v.strip("%").lower()
                    bucket = [x for x in bucket if x.route_number and needle in x.route_number.lower()]
                elif "route_name" in k and isinstance(v, str):
                    needle = v.strip("%").lower()
                    bucket = [x for x in bucket if needle in x.route_name.lower()]
                elif "transport_mode" in k:
                    bucket = [x for x in bucket if x.transport_mode == v]
                elif "data_status" in k:
                    bucket = [x for x in bucket if x.data_status == v]
                elif "agency_id" in k:
                    bucket = [x for x in bucket if x.agency_id == v]
                elif "name" in k and isinstance(v, str):
                    needle = v.strip("%").lower()
                    bucket = [x for x in bucket if x.agency and needle in x.agency.name.lower()]
                elif "external_id" in k:
                    bucket = [x for x in bucket if x.external_id == v]
                elif k.startswith("id_"):
                    bucket = [x for x in bucket if x.id == v]
        elif entity is TransitRouteStop:
            for k, v in params.items():
                if "route_id" in k:
                    bucket = [x for x in bucket if x.route_id == v]
                elif "stop_sequence" in k:
                    bucket = [x for x in bucket if x.stop_sequence == v]
                elif k.startswith("id_"):
                    if "!= :" in sql:
                        bucket = [x for x in bucket if x.id != v]
                    else:
                        bucket = [x for x in bucket if x.id == v]
            bucket.sort(key=lambda x: x.stop_sequence)
        elif entity is TransitSchedule:
            for k, v in params.items():
                if "route_id" in k:
                    bucket = [x for x in bucket if x.route_id == v]
                elif "data_status" in k:
                    bucket = [x for x in bucket if x.data_status == v]
                elif k.startswith("id_"):
                    bucket = [x for x in bucket if x.id == v]
        elif entity is TransitFare:
            route_id_val = params.get("route_id_1")
            agency_id_val = params.get("agency_id_1")
            if route_id_val is not None and agency_id_val is not None:
                bucket = [
                    x
                    for x in bucket
                    if x.route_id == route_id_val
                    or (x.agency_id == agency_id_val and x.route_id is None)
                ]
            for k, v in params.items():
                if "fare_type" in k:
                    bucket = [x for x in bucket if x.fare_type == v]
                elif "concession_type" in k:
                    bucket = [x for x in bucket if x.concession_type == v]
                elif "data_status" in k:
                    bucket = [x for x in bucket if x.data_status == v]
                elif k.startswith("id_"):
                    bucket = [x for x in bucket if x.id == v]

        return bucket

    def scalar(self, stmt):
        entity = self._entity_from_stmt(stmt)
        bucket = self._filter_bucket(entity, stmt)
        sql = str(stmt).lower()
        if "count(" in sql:
            return len(bucket)
        return bucket[0] if bucket else None

    def scalars(self, stmt):
        entity = self._entity_from_stmt(stmt)
        bucket = self._filter_bucket(entity, stmt)
        compiled = stmt.compile()
        params = compiled.params
        offset = int(params.get("param_2", 0)) if "offset" in str(stmt).lower() else 0
        limit = None
        for k, v in params.items():
            if "param_" in k:
                # SQLAlchemy binds limit/offset in order
                pass
        if stmt._limit_clause is not None:
            limit_val = getattr(stmt._limit_clause, "value", None)
            offset_val = getattr(stmt._offset_clause, "value", 0) or 0
            if limit_val is not None:
                bucket = bucket[int(offset_val) : int(offset_val) + int(limit_val)]
        elif offset:
            bucket = bucket[offset:]
        return SimpleNamespace(all=lambda: bucket, unique=lambda: SimpleNamespace(all=lambda: bucket))

    def add(self, obj) -> None:
        if getattr(obj, "id", None) is None:
            obj.id = uuid4()
        if getattr(obj, "created_at", None) is None and hasattr(obj, "created_at"):
            obj.created_at = datetime.now(timezone.utc)
        if isinstance(obj, TransportDataSource) and obj.retrieved_at is None:
            obj.retrieved_at = datetime.now(timezone.utc)
        self._bucket(type(obj)).append(obj)

    def delete(self, obj) -> None:
        self._bucket(type(obj)).remove(obj)

    def commit(self) -> None:
        return None

    def refresh(self, _obj) -> None:
        return None


def _seed_sample_graph(db: InMemoryTransportDb):
    now = datetime.now(timezone.utc)
    src = TransportDataSource(
        id=uuid4(),
        source_name="Synthetic Audit Source",
        source_url="https://example.invalid/transit",
        source_type="official_website",
        retrieved_at=now,
        verification_status="unverified",
    )
    db.sources.append(src)

    agency = TransportAgency(
        id=uuid4(),
        name="City Mobility Corp",
        agency_type="city_bus",
        contact_information="info@example.invalid",
        website="https://example.invalid",
        created_at=now,
    )
    db.agencies.append(agency)

    stop1 = TransitStop(
        id=uuid4(),
        external_id="S1",
        name="Central Station",
        latitude=19.8615,
        longitude=75.3113,
        locality="Station Road",
        wheelchair_boarding_status="unknown",
        data_status="verified",
        source_id=src.id,
        source=src,
        last_verified_at=now,
        created_at=now,
    )
    stop2 = TransitStop(
        id=uuid4(),
        external_id="S2",
        name="CIDCO Bus Stand",
        latitude=19.8762,
        longitude=75.3600,
        locality="CIDCO",
        wheelchair_boarding_status="unknown",
        data_status="estimated",
        source_id=src.id,
        source=src,
        created_at=now,
    )
    stop_no_coords = TransitStop(
        id=uuid4(),
        external_id="S3",
        name="Unlocated Depot",
        latitude=None,
        longitude=None,
        locality="Outer Ring",
        wheelchair_boarding_status="unknown",
        data_status="unavailable",
        source_id=src.id,
        source=src,
        created_at=now,
    )
    db.stops.extend([stop1, stop2, stop_no_coords])

    route1 = TransitRoute(
        id=uuid4(),
        external_id="R1",
        agency_id=agency.id,
        agency=agency,
        route_number="101",
        route_name="Station - CIDCO Express",
        transport_mode="city_bus",
        direction="outbound",
        origin_stop_id=stop1.id,
        origin_stop=stop1,
        destination_stop_id=stop2.id,
        destination_stop=stop2,
        data_status="outdated",
        source_id=src.id,
        source=src,
        created_at=now,
    )
    db.routes.append(route1)

    rs1 = TransitRouteStop(
        id=uuid4(),
        route_id=route1.id,
        stop_id=stop1.id,
        stop=stop1,
        stop_sequence=1,
        estimated_distance_from_previous=0.0,
    )
    rs2 = TransitRouteStop(
        id=uuid4(),
        route_id=route1.id,
        stop_id=stop2.id,
        stop=stop2,
        stop_sequence=2,
        estimated_distance_from_previous=5.4,
    )
    db.route_stops.extend([rs1, rs2])

    sched = TransitSchedule(
        id=uuid4(),
        route_id=route1.id,
        direction="outbound",
        first_departure=time(6, 30),
        last_departure=time(21, 30),
        frequency_minutes=30,
        operating_days="daily",
        data_status="estimated",
        source_id=src.id,
        source=src,
        created_at=now,
    )
    db.schedules.append(sched)

    fare_route = TransitFare(
        id=uuid4(),
        agency_id=agency.id,
        route_id=route1.id,
        fare_type="flat",
        adult_fare=Decimal("20.00"),
        child_fare=Decimal("10.00"),
        data_status="outdated",
        source_id=src.id,
        source=src,
        created_at=now,
    )
    fare_agency = TransitFare(
        id=uuid4(),
        agency_id=agency.id,
        route_id=None,
        fare_type="concession",
        concession_type="student",
        adult_fare=None,
        data_status="unavailable",
        source_id=src.id,
        source=src,
        created_at=now,
    )
    db.fares.extend([fare_route, fare_agency])
    return SimpleNamespace(src=src, agency=agency, stop1=stop1, stop2=stop2, stop_no_coords=stop_no_coords, route1=route1)


def _override_db(db):
    def _dep():
        yield db

    app.dependency_overrides[get_db] = _dep


@pytest.fixture
def admin_env(monkeypatch):
    monkeypatch.setattr(
        "app.routers.accessibility.get_settings",
        lambda: SimpleNamespace(admin_api_token="test-admin-secret", max_upload_size_bytes=5 * 1024 * 1024),
    )


def test_public_endpoints_and_data_quality_transparency():
    db = InMemoryTransportDb()
    seeded = _seed_sample_graph(db)
    _override_db(db)
    try:
        # 1. Agencies
        r_ag = client.get("/api/v1/transport/agencies?search=City&limit=10&offset=0")
        assert r_ag.status_code == 200
        assert r_ag.json()["total"] == 1

        # 2. Routes + filtering
        r_rt = client.get("/api/v1/transport/routes?route_number=101&transport_mode=city_bus&data_status=outdated")
        assert r_rt.status_code == 200
        rt_body = r_rt.json()
        assert rt_body["total"] == 1
        assert rt_body["routes"][0]["data_quality"]["is_outdated"] is True
        assert rt_body["routes"][0]["data_quality"]["is_verified"] is False
        assert rt_body["routes"][0]["data_quality"]["source"]["source_name"] == "Synthetic Audit Source"

        # 3. Route detail
        r_det = client.get(f"/api/v1/transport/routes/{seeded.route1.id}")
        assert r_det.status_code == 200
        assert r_det.json()["stop_count"] == 2
        assert r_det.json()["schedule_count"] == 1
        assert r_det.json()["fare_count"] == 2

        # 4. Route stops
        r_rs = client.get(f"/api/v1/transport/routes/{seeded.route1.id}/stops")
        assert r_rs.status_code == 200
        stops_list = r_rs.json()["stops"]
        assert [s["stop_sequence"] for s in stops_list] == [1, 2]

        # 5. Stops list + has_coordinates filter
        r_st = client.get("/api/v1/transport/stops?has_coordinates=false")
        assert r_st.status_code == 200
        assert r_st.json()["total"] == 1
        assert r_st.json()["stops"][0]["has_coordinates"] is False
        assert r_st.json()["stops"][0]["data_quality"]["is_unavailable"] is True

        # 6. Single stop
        r_s1 = client.get(f"/api/v1/transport/stops/{seeded.stop1.id}")
        assert r_s1.status_code == 200
        assert r_s1.json()["data_quality"]["is_verified"] is True

        # 7. Nearby stops (excludes stop_no_coords)
        r_near = client.get("/api/v1/transport/stops/nearby?latitude=19.8615&longitude=75.3113&radius_km=1.0")
        assert r_near.status_code == 200
        near_body = r_near.json()
        assert near_body["total_matches"] == 1
        assert near_body["excluded_missing_coordinates_count"] == 1
        assert near_body["stops"][0]["stop"]["name"] == "Central Station"
        assert near_body["stops"][0]["distance_km"] == 0.0

        # 8. Schedules
        r_sched = client.get(f"/api/v1/transport/routes/{seeded.route1.id}/schedules")
        assert r_sched.status_code == 200
        assert r_sched.json()["schedules"][0]["data_quality"]["is_estimated"] is True

        # 9. Fares
        r_fare = client.get(f"/api/v1/transport/routes/{seeded.route1.id}/fares")
        assert r_fare.status_code == 200
        fares = r_fare.json()["fares"]
        assert len(fares) == 2
        assert {f["scope"] for f in fares} == {"route_specific", "agency_general"}
    finally:
        app.dependency_overrides.clear()


def test_missing_records_and_invalid_uuids():
    db = InMemoryTransportDb()
    _override_db(db)
    try:
        missing_id = uuid4()
        assert client.get(f"/api/v1/transport/routes/{missing_id}").status_code == 404
        assert client.get(f"/api/v1/transport/routes/{missing_id}/stops").status_code == 404
        assert client.get(f"/api/v1/transport/routes/{missing_id}/schedules").status_code == 404
        assert client.get(f"/api/v1/transport/routes/{missing_id}/fares").status_code == 404
        assert client.get(f"/api/v1/transport/stops/{missing_id}").status_code == 404

        assert client.get("/api/v1/transport/routes/not-a-uuid").status_code == 422
        assert client.get("/api/v1/transport/stops/not-a-uuid").status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_pagination_and_haversine_helper():
    db = InMemoryTransportDb()
    _seed_sample_graph(db)
    _override_db(db)
    try:
        p1 = client.get("/api/v1/transport/stops?limit=1&offset=0")
        p2 = client.get("/api/v1/transport/stops?limit=1&offset=1")
        assert p1.status_code == 200 and p2.status_code == 200
        assert p1.json()["total"] == 3
        assert len(p1.json()["stops"]) == 1
        assert p1.json()["stops"][0]["id"] != p2.json()["stops"][0]["id"]
        assert _haversine_km(19.8615, 75.3113, 19.8762, 75.3600) > 4.0
    finally:
        app.dependency_overrides.clear()


def test_admin_auth_and_duplicate_prevention(admin_env, monkeypatch):
    db = InMemoryTransportDb()
    _override_db(db)
    try:
        # Unauthorized without header
        assert client.post("/api/v1/admin/transport/agencies", json={"name": "A", "agency_type": "city_bus"}).status_code == 401

        headers = {"X-Admin-Token": "test-admin-secret"}
        src_res = client.post(
            "/api/v1/admin/transport/sources",
            headers=headers,
            json={"source_name": "Field Survey", "source_type": "field_survey", "verification_status": "unverified"},
        )
        assert src_res.status_code == 201
        src_id = src_res.json()["id"]

        # Duplicate source rejected
        dup_src = client.post(
            "/api/v1/admin/transport/sources",
            headers=headers,
            json={"source_name": "Field Survey", "source_type": "field_survey"},
        )
        assert dup_src.status_code == 409

        # Create agency + duplicate rejected
        ag_res = client.post(
            "/api/v1/admin/transport/agencies",
            headers=headers,
            json={"name": "Civic Transit", "agency_type": "city_bus"},
        )
        assert ag_res.status_code == 201
        ag_id = ag_res.json()["id"]
        assert (
            client.post(
                "/api/v1/admin/transport/agencies",
                headers=headers,
                json={"name": "Civic Transit", "agency_type": "city_bus"},
            ).status_code
            == 409
        )

        # Create stop without coords + update
        st_res = client.post(
            "/api/v1/admin/transport/stops",
            headers=headers,
            json={"external_id": "EXT-1", "name": "Stop Alpha", "source_id": src_id},
        )
        assert st_res.status_code == 201
        stop_id = st_res.json()["id"]
        assert st_res.json()["has_coordinates"] is False

        # Create route + attach stop + duplicate sequence rejected
        rt_res = client.post(
            "/api/v1/admin/transport/routes",
            headers=headers,
            json={
                "external_id": "RT-1",
                "agency_id": ag_id,
                "route_number": "7",
                "route_name": "Alpha Loop",
                "transport_mode": "city_bus",
                "source_id": src_id,
            },
        )
        assert rt_res.status_code == 201
        route_id = rt_res.json()["id"]

        rs_res = client.post(
            f"/api/v1/admin/transport/routes/{route_id}/stops",
            headers=headers,
            json={"stop_id": stop_id, "stop_sequence": 1},
        )
        assert rs_res.status_code == 201
        assert (
            client.post(
                f"/api/v1/admin/transport/routes/{route_id}/stops",
                headers=headers,
                json={"stop_id": stop_id, "stop_sequence": 1},
            ).status_code
            == 409
        )
    finally:
        app.dependency_overrides.clear()


def test_postgresql_integration_read_only_query():
    """Verify real PostgreSQL 17 query execution against public transport tables without mutating data."""
    connected, err = check_database_connection()
    if not connected:
        pytest.skip(f"PostgreSQL database is not reachable in this environment ({err}).")

    db = SessionLocal()
    try:
        res = list_routes(db, limit=5, offset=0)
        assert res.total >= 0
        assert res.limit == 5
        assert res.offset == 0
    finally:
        db.close()
