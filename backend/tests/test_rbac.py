from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()
    client.cookies.clear()


def test_guest_cannot_plan_journey():
    response = client.post(
        "/api/v1/journeys/plan",
        json={"origin": "MIT", "destination": "Railway Station"},
    )
    assert response.status_code == 401


def test_guest_cannot_use_ai_journey_endpoint():
    response = client.post(
        "/api/v1/ai/interpret-journey",
        json={"query": "MIT to Railway Station"},
    )
    assert response.status_code == 401


def test_guest_cannot_submit_report():
    response = client.post(
        "/api/v1/reports/",
        data={
            "category": "other",
            "title": "Blocked walkway",
            "description": "The walkway is blocked near the station entrance.",
            "location_name": "Railway Station",
        },
    )
    assert response.status_code == 401


def test_guest_cannot_view_dashboard():
    response = client.get("/api/v1/dashboard/stats")
    assert response.status_code == 401
