from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.services.location_service import ResolvedLocation
from app.services.routing_service import OsrmRouteCandidate

client = TestClient(app)


def _make_record(
    *,
    location_name: str = "Test Transit Hub",
    wheelchair_accessible: bool | None = None,
    step_free_access: bool | None = None,
    has_seating: bool | None = None,
    tactile_paving: bool | None = None,
    data_status: str = "verified",
):
    now = datetime.now(timezone.utc)
    return SimpleNamespace(
        id=uuid4(),
        location_name=location_name,
        wheelchair_accessible=wheelchair_accessible,
        step_free_access=step_free_access,
        has_seating=has_seating,
        tactile_paving=tactile_paving,
        data_status=data_status,
        source_name="Field Audit",
        last_verified_at=now if data_status == "verified" else None,
        notes="Test record",
        created_at=now,
        updated_at=now,
    )


class FakeAccessibilityDb:
    def __init__(self, records=None):
        self.records = records or []
        self.committed = False

    def scalar(self, stmt):
        sql_text = str(stmt)
        if "count(" in sql_text.lower():
            return len(self.records)
        return self.records[0] if self.records else None

    def scalars(self, _stmt):
        return SimpleNamespace(all=lambda: self.records)

    def add(self, obj):
        if obj not in self.records:
            self.records.append(obj)

    def commit(self):
        self.committed = True

    def refresh(self, _obj):
        pass


def test_accessibility_status_endpoint():
    res = client.get("/api/v1/accessibility/status")
    assert res.status_code == 200
    assert res.json()["status"] == "active"


def test_verified_wheelchair_accessible_location():
    rec = _make_record(
        wheelchair_accessible=True,
        step_free_access=True,
        has_seating=True,
        tactile_paving=True,
        data_status="verified",
    )
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([rec])
    try:
        res = client.post(
            "/api/v1/accessibility/assess",
            json={
                "location_id": str(rec.id),
                "wheelchair_required": True,
                "avoid_stairs": True,
                "require_seating": True,
                "tactile_paving_required": True,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["result"] == "suitable_based_on_verified_data"
        assert body["verification_status"] == "verified"
    finally:
        app.dependency_overrides.clear()


def test_verified_wheelchair_inaccessible_location():
    rec = _make_record(wheelchair_accessible=False, data_status="verified")
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([rec])
    try:
        res = client.post(
            "/api/v1/accessibility/assess",
            json={"location_id": str(rec.id), "wheelchair_required": True},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["result"] == "unsuitable_based_on_verified_data"
        assert any("not wheelchair accessible" in w.lower() for w in body["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_unknown_wheelchair_accessibility_never_suitable():
    rec = _make_record(wheelchair_accessible=None, data_status="verified")
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([rec])
    try:
        res = client.post(
            "/api/v1/accessibility/assess",
            json={"location_id": str(rec.id), "wheelchair_required": True},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["result"] == "insufficient_information"
        assert any("wheelchair" in w.lower() for w in body["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_verified_and_unknown_step_free_access():
    verified_rec = _make_record(step_free_access=True, data_status="verified")
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([verified_rec])
    try:
        ok_res = client.post(
            "/api/v1/accessibility/assess",
            json={"location_id": str(verified_rec.id), "avoid_stairs": True},
        )
        assert ok_res.json()["result"] == "suitable_based_on_verified_data"
    finally:
        app.dependency_overrides.clear()

    unknown_rec = _make_record(step_free_access=None, data_status="unverified")
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([unknown_rec])
    try:
        unk_res = client.post(
            "/api/v1/accessibility/assess",
            json={"location_id": str(unknown_rec.id), "avoid_stairs": True},
        )
        body = unk_res.json()
        assert body["result"] == "insufficient_information"
        assert any("step-free" in w.lower() for w in body["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_seating_and_tactile_paving_information():
    rec = _make_record(
        has_seating=True,
        tactile_paving=False,
        data_status="verified",
    )
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([rec])
    try:
        seat_res = client.post(
            "/api/v1/accessibility/assess",
            json={"location_id": str(rec.id), "require_seating": True},
        )
        assert seat_res.json()["result"] == "suitable_based_on_verified_data"

        tactile_res = client.post(
            "/api/v1/accessibility/assess",
            json={"location_id": str(rec.id), "tactile_paving_required": True},
        )
        body = tactile_res.json()
        assert body["result"] == "unsuitable_based_on_verified_data"
        assert any("tactile paving" in w.lower() for w in body["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_missing_location_returns_404_and_assess_returns_insufficient():
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([])
    try:
        detail_res = client.get(f"/api/v1/accessibility/locations/{uuid4()}")
        assert detail_res.status_code == 404

        assess_res = client.post(
            "/api/v1/accessibility/assess",
            json={"location_name": "Nonexistent Stop", "wheelchair_required": True},
        )
        assert assess_res.status_code == 200
        assert assess_res.json()["result"] == "insufficient_information"
    finally:
        app.dependency_overrides.clear()


def test_invalid_accessibility_request_rejected():
    res = client.post(
        "/api/v1/accessibility/assess",
        json={"wheelchair_required": True, "unknown_field": 123},
    )
    assert res.status_code == 422


def test_multiple_requirements_with_missing_walking_distance():
    rec = _make_record(
        wheelchair_accessible=True,
        step_free_access=True,
        has_seating=True,
        tactile_paving=True,
        data_status="verified",
    )
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([rec])
    try:
        res = client.post(
            "/api/v1/accessibility/assess",
            json={
                "location_id": str(rec.id),
                "wheelchair_required": True,
                "avoid_stairs": True,
                "minimize_walking": True,
                "require_seating": True,
            },
        )
        body = res.json()
        assert body["result"] == "insufficient_information"
        assert any("walking distance is unknown" in w.lower() for w in body["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_journey_planner_prevents_misleading_accessibility_recommendation(monkeypatch):
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([])

    async def _resolve(raw, **_kwargs):
        label = raw["name"] if isinstance(raw, dict) else str(raw)
        return ResolvedLocation(
            label=label,
            lat=19.86,
            lon=75.32,
            resolution_source="OpenStreetMap Nominatim",
            data_status="estimated",
        )

    async def _route(*_args, **_kwargs):
        return [
            OsrmRouteCandidate(
                route_index=1,
                distance_meters=3500.0,
                duration_seconds=540.0,
                geometry={"type": "LineString", "coordinates": [[75.32, 19.86], [75.33, 19.87]]},
                profile="driving",
            )
        ]

    monkeypatch.setattr("app.services.journey_service.resolve_location", _resolve)
    monkeypatch.setattr("app.services.journey_service.fetch_osrm_road_routes", _route)

    try:
        res = client.post(
            "/api/v1/journeys/plan",
            json={
                "origin": "MIT Chhatrapati Sambhajinagar",
                "destination": "Railway Station",
                "travel_preference": "most_accessible",
                "accessibility_requirements": {
                    "wheelchair": True,
                    "avoid_stairs": True,
                    "minimize_walking": True,
                },
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["recommended_journey"] is None
        assert body["journeys"][0]["accessibility"]["assessment_result"] == "insufficient_information"
        assert any("no journey is recommended as accessible" in w.lower() for w in body["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_admin_write_protection(monkeypatch):
    rec = _make_record(wheelchair_accessible=None, data_status="unverified")
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityDb([rec])

    try:
        # 1. Disabled when ADMIN_API_TOKEN is empty
        monkeypatch.setattr(
            "app.routers.accessibility.get_settings",
            lambda: SimpleNamespace(admin_api_token=""),
        )
        disabled_res = client.put(
            f"/api/v1/accessibility/locations/{rec.id}",
            json={"wheelchair_accessible": True, "data_status": "verified"},
        )
        assert disabled_res.status_code == 403

        # 2. Unauthorized when token is missing or wrong
        monkeypatch.setattr(
            "app.routers.accessibility.get_settings",
            lambda: SimpleNamespace(admin_api_token="test-secret-token"),
        )
        bad_res = client.put(
            f"/api/v1/accessibility/locations/{rec.id}",
            headers={"X-Admin-Token": "wrong-token"},
            json={"wheelchair_accessible": True, "data_status": "verified"},
        )
        assert bad_res.status_code == 401

        # 3. Succeeds only with matching admin token
        ok_res = client.put(
            f"/api/v1/accessibility/locations/{rec.id}",
            headers={"X-Admin-Token": "test-secret-token"},
            json={
                "wheelchair_accessible": True,
                "data_status": "verified",
                "source_name": "Civic Audit",
            },
        )
        assert ok_res.status_code == 200
        assert ok_res.json()["wheelchair_accessible"] is True
        assert ok_res.json()["data_status"] == "verified"
    finally:
        app.dependency_overrides.clear()
