from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.database import get_db
from app.main import app


class FakeSessionZero:
    """Minimal mock SQLAlchemy session returning zero counts."""

    def scalar(self, _stmt):
        return 0


class FakeSessionError:
    """Mock SQLAlchemy session simulating a PostgreSQL outage."""

    def scalar(self, _stmt):
        raise OperationalError("SELECT 1", {}, Exception("Connection refused"))


client = TestClient(app)


def test_root_welcome():
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "SAARTHI API"
    assert body["docs_url"] == "/docs"


def test_swagger_docs_available():
    response = client.get("/docs")
    assert response.status_code == 200
    assert "Swagger UI" in response.text


def test_health_when_db_connected(monkeypatch):
    monkeypatch.setattr(
        "app.main.check_database_connection",
        lambda: (True, None),
    )
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"


def test_health_when_db_unavailable(monkeypatch):
    monkeypatch.setattr(
        "app.main.check_database_connection",
        lambda: (False, "OperationalError"),
    )
    response = client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"


def test_dashboard_stats_zero_counts():
    app.dependency_overrides[get_db] = lambda: FakeSessionZero()
    try:
        response = client.get("/api/v1/dashboard/stats")
        assert response.status_code == 200
        body = response.json()
        assert body["community_reports_count"] == 0
        assert body["report_categories_count"] == 0
        assert body["report_statuses_count"] == 0
        assert body["accessibility_records_count"] == 0
    finally:
        app.dependency_overrides.clear()


def test_dashboard_stats_handles_db_error():
    app.dependency_overrides[get_db] = lambda: FakeSessionError()
    try:
        response = client.get("/api/v1/dashboard/stats")
        assert response.status_code == 503
        assert "Database unavailable" in response.json()["detail"]
    finally:
        app.dependency_overrides.clear()


def test_placeholder_routers_respond():
    for path, module_name in [
        ("/api/v1/journeys/status", "journeys"),
        ("/api/v1/reports/status", "reports"),
        ("/api/v1/accessibility/status", "accessibility"),
    ]:
        res = client.get(path)
        assert res.status_code == 200
        assert res.json()["module"] == module_name
