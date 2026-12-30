from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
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

client = TestClient(app)


class FakeTransitDb:
    """In-memory SQLAlchemy Session stand-in for isolated Phase 6.3 tests."""

    def __init__(self, *, fail_on_commit: bool = False) -> None:
        self.sources: list[TransportDataSource] = []
        self.agencies: list[TransportAgency] = []
        self.stops: list[TransitStop] = []
        self.routes: list[TransitRoute] = []
        self.route_stops: list[TransitRouteStop] = []
        self.schedules: list[TransitSchedule] = []
        self.fares: list[TransitFare] = []
        self._pending: list[object] = []
        self.fail_on_commit = fail_on_commit
        self.commit_count = 0
        self.rolled_back = False

    def _bucket_for(self, model_cls):
        mapping = {
            TransportDataSource: self.sources,
            TransportAgency: self.agencies,
            TransitStop: self.stops,
            TransitRoute: self.routes,
            TransitRouteStop: self.route_stops,
            TransitSchedule: self.schedules,
            TransitFare: self.fares,
        }
        return mapping[model_cls]

    def _entity_from_stmt(self, stmt):
        sql_text = str(stmt).lower()
        if "from transport_data_sources" in sql_text:
            return TransportDataSource
        if "from transport_agencies" in sql_text:
            return TransportAgency
        if "from transit_stops" in sql_text:
            return TransitStop
        if "from transit_routes" in sql_text:
            return TransitRoute
        if "from transit_route_stops" in sql_text:
            return TransitRouteStop
        if "from transit_schedules" in sql_text:
            return TransitSchedule
        if "from transit_fares" in sql_text:
            return TransitFare
        raise AssertionError(f"Unexpected statement in FakeTransitDb: {sql_text}")

    def scalar(self, stmt):
        entity = self._entity_from_stmt(stmt)
        bucket = self._bucket_for(entity)
        sql_text = str(stmt).lower()
        if "count(" in sql_text:
            return len(bucket)
        params = list(stmt.compile().params.values())
        if "where " in sql_text and params:
            val = params[0]
            if "lower(transport_agencies.name)" in sql_text:
                return next((x for x in bucket if x.name.lower() == str(val).lower()), None)
            if "transport_agencies.name" in sql_text:
                return next((x for x in bucket if x.name == val), None)
            if "transport_data_sources.source_name" in sql_text:
                return next((x for x in bucket if x.source_name == val), None)
            if "transport_data_sources.id" in sql_text:
                return next((x for x in bucket if x.id == val), None)
            if "external_id" in sql_text:
                return next((x for x in bucket if x.external_id == val), None)
            if "transit_route_stops.route_id" in sql_text and len(params) >= 2:
                return next(
                    (x for x in bucket if x.route_id == params[0] and x.stop_sequence == params[1]),
                    None,
                )
        return bucket[0] if bucket else None

    def scalars(self, stmt):
        entity = self._entity_from_stmt(stmt)
        bucket = list(self._bucket_for(entity))
        return SimpleNamespace(all=lambda: bucket)

    def add(self, obj) -> None:
        if getattr(obj, "id", None) is None:
            obj.id = uuid4()
        self._pending.append(obj)

    def commit(self) -> None:
        if self.fail_on_commit:
            raise SQLAlchemyError("Simulated database commit failure")
        for obj in self._pending:
            bucket = self._bucket_for(type(obj))
            bucket.append(obj)
        self._pending.clear()
        self.commit_count += 1

    def rollback(self) -> None:
        self._pending.clear()
        self.rolled_back = True


@pytest.fixture
def admin_env(monkeypatch):
    monkeypatch.setattr(
        "app.routers.accessibility.get_settings",
        lambda: SimpleNamespace(admin_api_token="test-admin-secret", max_upload_size_bytes=5 * 1024 * 1024),
    )
    monkeypatch.setattr(
        "app.routers.admin_transport.get_settings",
        lambda: SimpleNamespace(admin_api_token="test-admin-secret", max_upload_size_bytes=5 * 1024 * 1024),
    )


def _seed_source(db: FakeTransitDb, name: str = "Official City Bus Portal") -> TransportDataSource:
    src = TransportDataSource(
        id=uuid4(),
        source_name=name,
        source_url="https://example.invalid/transit",
        source_type="official_website",
        retrieved_at=datetime.now(timezone.utc),
        verification_status="unverified",
    )
    db.sources.append(src)
    return src


def _override_db(db: FakeTransitDb):
    def _dep():
        yield db

    app.dependency_overrides[get_db] = _dep


def _csv_file(filename: str, content: str):
    return {"file": (filename, BytesIO(content.encode("utf-8")), "text/csv")}


def test_admin_auth_required_for_transport_endpoints(monkeypatch):
    db = FakeTransitDb()
    _override_db(db)
    try:
        monkeypatch.setattr(
            "app.routers.accessibility.get_settings",
            lambda: SimpleNamespace(admin_api_token=""),
        )
        res_disabled = client.get("/api/v1/admin/transport/imports/status")
        assert res_disabled.status_code == 403

        monkeypatch.setattr(
            "app.routers.accessibility.get_settings",
            lambda: SimpleNamespace(admin_api_token="secret-token"),
        )
        res_missing = client.get("/api/v1/admin/transport/imports/status")
        assert res_missing.status_code == 401

        res_wrong = client.get(
            "/api/v1/admin/transport/imports/status",
            headers={"X-Admin-Token": "wrong-token"},
        )
        assert res_wrong.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_valid_agencies_and_stops_dry_run_immutability(admin_env):
    db = FakeTransitDb()
    src = _seed_source(db)
    _override_db(db)
    try:
        agencies_csv = (
            "name,agency_type,contact_information,website\n"
            "City Bus Corp,city_bus,info@example.invalid,https://example.invalid\n"
        )
        res = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "agencies"},
            files=_csv_file("agencies.csv", agencies_csv),
        )
        assert res.status_code == 200
        body = res.json()
        assert body["import_status"] == "dry_run_passed"
        assert body["total_records"] == 1
        assert body["valid_records"] == 1
        assert body["invalid_records"] == 0
        assert len(db.agencies) == 0
        assert db.commit_count == 0

        stops_csv = (
            "external_id,name,latitude,longitude,locality,landmark,wheelchair_boarding_status,data_status,source_name,last_verified_at\n"
            "STOP-1,Central Bus Stand,19.8762,75.3433,Central,,unknown,unverified,Official City Bus Portal,\n"
            "STOP-2,Station Road,,,,,unknown,unverified,Official City Bus Portal,\n"
        )
        res_stops = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "stops", "default_source_id": str(src.id)},
            files=_csv_file("stops.csv", stops_csv),
        )
        assert res_stops.status_code == 200
        stops_body = res_stops.json()
        assert stops_body["import_status"] == "dry_run_passed"
        assert stops_body["valid_records"] == 2
        assert len(db.stops) == 0
        assert db.commit_count == 0
    finally:
        app.dependency_overrides.clear()


def test_missing_columns_and_invalid_uuid(admin_env):
    db = FakeTransitDb()
    _override_db(db)
    try:
        bad_csv = "name,agency_type\nCity Bus Corp,city_bus\n"
        res = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "agencies"},
            files=_csv_file("agencies.csv", bad_csv),
        )
        assert res.status_code == 200
        body = res.json()
        assert body["import_status"] == "dry_run_failed"
        assert any("Missing required CSV columns" in err["message"] for err in body["errors"])

        res_uuid = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "stops", "default_source_id": "not-a-uuid"},
            files=_csv_file("stops.csv", bad_csv),
        )
        assert res_uuid.status_code == 422
    finally:
        app.dependency_overrides.clear()


def test_invalid_coordinates_and_missing_provenance(admin_env):
    db = FakeTransitDb()
    _seed_source(db)
    _override_db(db)
    try:
        stops_csv = (
            "external_id,name,latitude,longitude,locality,landmark,wheelchair_boarding_status,data_status,source_name,last_verified_at\n"
            "S1,Bad Lat,95.0,75.3,Area,,unknown,unverified,Official City Bus Portal,\n"
            "S2,Half Coord,19.8,,Area,,unknown,unverified,Official City Bus Portal,\n"
            "S3,No Source,19.8,75.3,Area,,unknown,unverified,,\n"
            "S4,Unknown Source,19.8,75.3,Area,,unknown,unverified,Unknown Org,\n"
        )
        res = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "stops"},
            files=_csv_file("stops.csv", stops_csv),
        )
        assert res.status_code == 200
        body = res.json()
        assert body["import_status"] == "dry_run_failed"
        assert body["invalid_records"] == 4
        fields = {err["field"] for err in body["errors"]}
        assert "latitude" in fields
        assert "source_name" in fields
    finally:
        app.dependency_overrides.clear()


def test_missing_foreign_keys_and_duplicate_route_stop_sequences(admin_env):
    db = FakeTransitDb()
    src = _seed_source(db)
    agency = TransportAgency(id=uuid4(), name="City Bus Corp", agency_type="city_bus")
    db.agencies.append(agency)
    stop1 = TransitStop(
        id=uuid4(),
        external_id="S1",
        name="Stop One",
        wheelchair_boarding_status="unknown",
        data_status="unverified",
        source_id=src.id,
    )
    stop2 = TransitStop(
        id=uuid4(),
        external_id="S2",
        name="Stop Two",
        wheelchair_boarding_status="unknown",
        data_status="unverified",
        source_id=src.id,
    )
    db.stops.extend([stop1, stop2])
    route = TransitRoute(
        id=uuid4(),
        external_id="R1",
        agency_id=agency.id,
        route_number="1",
        route_name="Route One",
        transport_mode="city_bus",
        data_status="unverified",
        source_id=src.id,
    )
    db.routes.append(route)
    _override_db(db)
    try:
        routes_csv = (
            "external_id,agency_name,route_number,route_name,transport_mode,direction,origin_stop_external_id,destination_stop_external_id,data_status,source_name,last_verified_at\n"
            "R2,Missing Agency,2,Route Two,city_bus,outbound,S1,S999,unverified,Official City Bus Portal,\n"
        )
        res_routes = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "routes"},
            files=_csv_file("routes.csv", routes_csv),
        )
        assert res_routes.status_code == 200
        routes_body = res_routes.json()
        assert routes_body["import_status"] == "dry_run_failed"
        err_fields = {e["field"] for e in routes_body["errors"]}
        assert "agency_name" in err_fields
        assert "destination_stop_external_id" in err_fields

        rs_csv = (
            "route_external_id,stop_external_id,stop_sequence,estimated_distance_from_previous\n"
            "R1,S1,1,0\n"
            "R1,S2,1,1.5\n"
            "R1,S999,2,2.0\n"
        )
        res_rs = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "route_stops"},
            files=_csv_file("route_stops.csv", rs_csv),
        )
        assert res_rs.status_code == 200
        rs_body = res_rs.json()
        assert rs_body["import_status"] == "dry_run_failed"
        assert any(e["field"] == "stop_sequence" for e in rs_body["errors"])
        assert any(e["field"] == "stop_external_id" for e in rs_body["errors"])
    finally:
        app.dependency_overrides.clear()


def test_invalid_fares_and_invalid_schedules(admin_env):
    db = FakeTransitDb()
    src = _seed_source(db)
    agency = TransportAgency(id=uuid4(), name="City Bus Corp", agency_type="city_bus")
    db.agencies.append(agency)
    route = TransitRoute(
        id=uuid4(),
        external_id="R1",
        agency_id=agency.id,
        route_number="1",
        route_name="Route One",
        transport_mode="city_bus",
        data_status="unverified",
        source_id=src.id,
    )
    db.routes.append(route)
    _override_db(db)
    try:
        fares_csv = (
            "agency_name,route_external_id,fare_type,minimum_distance,maximum_distance,adult_fare,child_fare,concession_type,effective_from,effective_until,data_status,source_name,last_verified_at\n"
            "City Bus Corp,R1,distance_slab,10,5,-10,5,,2026-05-01,2026-04-01,unverified,Official City Bus Portal,\n"
        )
        res_fares = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "fares"},
            files=_csv_file("fares.csv", fares_csv),
        )
        assert res_fares.status_code == 200
        fares_body = res_fares.json()
        assert fares_body["import_status"] == "dry_run_failed"
        fare_fields = {e["field"] for e in fares_body["errors"]}
        assert {"maximum_distance", "adult_fare", "effective_until"} <= fare_fields

        schedules_csv = (
            "route_external_id,direction,first_departure,last_departure,frequency_minutes,operating_days,effective_from,effective_until,data_status,source_name,last_verified_at\n"
            "R1,outbound,09:00,08:00,0,daily,2026-05-01,2026-04-01,unverified,Official City Bus Portal,\n"
        )
        res_sched = client.post(
            "/api/v1/admin/transport/validate",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "schedules"},
            files=_csv_file("schedules.csv", schedules_csv),
        )
        assert res_sched.status_code == 200
        sched_body = res_sched.json()
        assert sched_body["import_status"] == "dry_run_failed"
        sched_fields = {e["field"] for e in sched_body["errors"]}
        assert {"last_departure", "frequency_minutes", "effective_until"} <= sched_fields
    finally:
        app.dependency_overrides.clear()


def test_safe_import_duplicates_and_rollback(admin_env):
    db = FakeTransitDb()
    _seed_source(db)
    _override_db(db)
    try:
        agencies_csv = (
            "name,agency_type,contact_information,website\n"
            "City Bus Corp,city_bus,,\n"
            "City Bus Corp,city_bus,,\n"
        )
        res1 = client.post(
            "/api/v1/admin/transport/import",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "agencies"},
            files=_csv_file("agencies.csv", agencies_csv),
        )
        assert res1.status_code == 200
        b1 = res1.json()
        assert b1["import_status"] == "completed_with_skips"
        assert b1["imported_records"] == 1
        assert b1["skipped_records"] == 1
        assert len(db.agencies) == 1

        # Re-importing same record skips without overwriting
        res2 = client.post(
            "/api/v1/admin/transport/import",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "agencies"},
            files=_csv_file("agencies.csv", agencies_csv),
        )
        assert res2.status_code == 200
        b2 = res2.json()
        assert b2["import_status"] == "completed_with_skips"
        assert b2["imported_records"] == 0
        assert b2["skipped_records"] == 2
        assert len(db.agencies) == 1

        # Status endpoint reflects counts and recent reports
        status_res = client.get(
            "/api/v1/admin/transport/imports/status",
            headers={"X-Admin-Token": "test-admin-secret"},
        )
        assert status_res.status_code == 200
        status_body = status_res.json()
        assert status_body["table_counts"]["transport_agencies"] == 1
        assert len(status_body["recent_reports"]) >= 2

        # Rollback on SQLAlchemyError
        db_fail = FakeTransitDb(fail_on_commit=True)
        _override_db(db_fail)
        agencies_clean = (
            "name,agency_type,contact_information,website\n"
            "Metro Transit,rail,,\n"
        )
        res_fail = client.post(
            "/api/v1/admin/transport/import",
            headers={"X-Admin-Token": "test-admin-secret"},
            data={"dataset_type": "agencies"},
            files=_csv_file("agencies.csv", agencies_clean),
        )
        assert res_fail.status_code == 200
        fail_body = res_fail.json()
        assert fail_body["import_status"] == "failed_rolled_back"
        assert fail_body["imported_records"] == 0
        assert db_fail.rolled_back is True
        assert len(db_fail.agencies) == 0
    finally:
        app.dependency_overrides.clear()
