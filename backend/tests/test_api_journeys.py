from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.services.location_service import LocationValidationError, ResolvedLocation
from app.services.routing_service import OsrmRouteCandidate, RoutingUnavailableError


class FakeAccessibilityEmptyDb:
    """Simulates PostgreSQL returning no matching accessibility_info rows."""

    def scalar(self, _stmt):
        return None


client = TestClient(app)


def _mock_resolve_success(raw_location, **_kwargs):
    label = (
        raw_location["name"]
        if isinstance(raw_location, dict)
        else str(raw_location)
    )
    if "MIT" in label:
        return ResolvedLocation(
            label=label,
            lat=19.8497,
            lon=75.3229,
            resolution_source="OpenStreetMap Nominatim",
            data_status="estimated",
        )
    return ResolvedLocation(
        label=label,
        lat=19.8601,
        lon=75.3112,
        resolution_source="OpenStreetMap Nominatim",
        data_status="estimated",
    )


def _mock_osrm_routes(*_args, **_kwargs):
    return [
        OsrmRouteCandidate(
            route_index=1,
            distance_meters=4200.0,
            duration_seconds=660.0,
            geometry={
                "type": "LineString",
                "coordinates": [[75.3229, 19.8497], [75.3112, 19.8601]],
            },
            profile="driving",
        ),
        OsrmRouteCandidate(
            route_index=2,
            distance_meters=5100.0,
            duration_seconds=780.0,
            geometry={
                "type": "LineString",
                "coordinates": [[75.3229, 19.8497], [75.315, 19.855], [75.3112, 19.8601]],
            },
            profile="driving",
        ),
    ]


def test_valid_journey_plan_request(monkeypatch):
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityEmptyDb()
    monkeypatch.setattr(
        "app.services.journey_service.resolve_location",
        _async_return(_mock_resolve_success),
    )
    monkeypatch.setattr(
        "app.services.journey_service.fetch_osrm_road_routes",
        _async_return(_mock_osrm_routes),
    )

    try:
        response = client.post(
            "/api/v1/journeys/plan",
            json={
                "origin": "MIT Chhatrapati Sambhajinagar",
                "destination": "Chhatrapati Sambhajinagar Railway Station",
                "travel_preference": "balanced",
                "budget_preference": "low",
                "accessibility_requirements": {
                    "wheelchair": False,
                    "avoid_stairs": False,
                    "minimize_walking": True,
                },
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert data["origin"] == "MIT Chhatrapati Sambhajinagar"
        assert data["destination"] == "Chhatrapati Sambhajinagar Railway Station"
        assert len(data["journeys"]) == 2
        assert data["recommended_journey"] is not None

        first = data["journeys"][0]
        assert first["journey_id"] == "osrm-road-1"
        assert first["transport_modes"] == ["road_estimate"]
        assert first["estimated_duration_min"] == 11.0
        assert first["distance_km"] == 4.2
        assert first["estimated_cost"] is None
        assert first["walking_distance_m"] is None
        assert first["data_verification_status"] == "estimated"
        assert first["accessibility"]["verification_status"] == "unknown"
        assert first["accessibility"]["wheelchair_accessible"] is None
        assert any("walking distance" in w.lower() for w in data["warnings"])
        assert any("fare" in w.lower() for w in data["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_missing_origin_rejected():
    response = client.post(
        "/api/v1/journeys/plan",
        json={"destination": "Chhatrapati Sambhajinagar Railway Station"},
    )
    assert response.status_code == 422


def test_missing_destination_rejected():
    response = client.post(
        "/api/v1/journeys/plan",
        json={"origin": "MIT Chhatrapati Sambhajinagar"},
    )
    assert response.status_code == 422


def test_invalid_preferences_rejected():
    response = client.post(
        "/api/v1/journeys/plan",
        json={
            "origin": "MIT Chhatrapati Sambhajinagar",
            "destination": "Railway Station",
            "travel_preference": "teleportation",
        },
    )
    assert response.status_code == 422


def test_invalid_coordinates_rejected():
    response = client.post(
        "/api/v1/journeys/plan",
        json={
            "origin": {"name": "Custom Origin", "lat": 120.0, "lon": 75.3},
            "destination": "Railway Station",
        },
    )
    assert response.status_code == 422

    partial_res = client.post(
        "/api/v1/journeys/plan",
        json={
            "origin": {"name": "Custom Origin", "lat": 19.87},
            "destination": "Railway Station",
        },
    )
    assert partial_res.status_code == 422


def test_unrecognised_location_returns_clear_error(monkeypatch):
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityEmptyDb()

    async def _raise_not_found(*_args, **_kwargs):
        raise LocationValidationError("Unrecognised location: 'Atlantis'.")

    monkeypatch.setattr(
        "app.services.journey_service.resolve_location",
        _raise_not_found,
    )

    try:
        response = client.post(
            "/api/v1/journeys/plan",
            json={
                "origin": "Atlantis",
                "destination": "Railway Station",
            },
        )
        assert response.status_code == 422
        body = response.json()
        assert body["success"] is False
        assert body["journeys"] == []
        assert "Unrecognised location" in body["warnings"][0]
    finally:
        app.dependency_overrides.clear()


def test_osrm_unavailable_returns_honest_503(monkeypatch):
    app.dependency_overrides[get_db] = lambda: FakeAccessibilityEmptyDb()
    monkeypatch.setattr(
        "app.services.journey_service.resolve_location",
        _async_return(_mock_resolve_success),
    )

    async def _raise_osrm_down(*_args, **_kwargs):
        raise RoutingUnavailableError("OSRM routing service unavailable (ConnectError).")

    monkeypatch.setattr(
        "app.services.journey_service.fetch_osrm_road_routes",
        _raise_osrm_down,
    )

    try:
        response = client.post(
            "/api/v1/journeys/plan",
            json={
                "origin": "MIT Chhatrapati Sambhajinagar",
                "destination": "Chhatrapati Sambhajinagar Railway Station",
            },
        )
        assert response.status_code == 503
        body = response.json()
        assert body["success"] is False
        assert body["journeys"] == []
        assert body["recommended_journey"] is None
        assert any("unavailable" in w.lower() for w in body["warnings"])
    finally:
        app.dependency_overrides.clear()


def test_journeys_status_and_providers_endpoints():
    status_res = client.get("/api/v1/journeys/status")
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "active_road_estimates_only"

    providers_res = client.get("/api/v1/journeys/providers")
    assert providers_res.status_code == 200
    body = providers_res.json()
    names = [p["name"] for p in body["providers"]]
    assert "OSRM Road Routing" in names
    assert "Public Transit GTFS & Fare Tables" in names


def _async_return(fn):
    async def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)

    return wrapper
