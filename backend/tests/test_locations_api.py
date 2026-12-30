from fastapi.testclient import TestClient
import httpx
import pytest

from app.main import app
from app.routers.locations import get_location_rate_limiter
from app.services.location_service import clear_location_search_cache

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_location_state():
    clear_location_search_cache()
    get_location_rate_limiter().reset()
    yield
    clear_location_search_cache()
    get_location_rate_limiter().reset()


def test_location_search_ambiguous_query_prioritizes_sambhajinagar(monkeypatch):
    async def mock_get(self, url, params=None, headers=None):
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json=[
                {
                    "place_id": "101",
                    "display_name": "MIT World Peace University, Pune, Maharashtra, India",
                    "name": "MIT World Peace University",
                    "lat": "18.5186",
                    "lon": "73.8151",
                    "category": "amenity",
                    "type": "university",
                },
                {
                    "place_id": "202",
                    "display_name": "Maharashtra Institute of Technology, Chhatrapati Sambhajinagar, Maharashtra, India",
                    "name": "Maharashtra Institute of Technology",
                    "lat": "19.8511",
                    "lon": "75.3227",
                    "category": "amenity",
                    "type": "college",
                },
            ],
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)

    res = client.get("/api/v1/locations/search?q=MIT&limit=5")
    assert res.status_code == 200
    body = res.json()
    assert body["total_results"] == 2
    assert body["cached"] is False
    assert "Sambhajinagar" in body["results"][0]["display_name"]
    assert body["results"][0]["data_status"] == "estimated"

    # Second identical call hits cache without calling Nominatim again
    res_cached = client.get("/api/v1/locations/search?q=MIT&limit=5")
    assert res_cached.status_code == 200
    assert res_cached.json()["cached"] is True


def test_location_search_cache_prevents_duplicate_upstream_calls(monkeypatch):
    call_count = 0

    async def mock_get(self, url, params=None, headers=None):
        nonlocal call_count
        call_count += 1
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json=[
                {
                    "place_id": "303",
                    "display_name": "CIDCO, Chhatrapati Sambhajinagar, Maharashtra, India",
                    "name": "CIDCO",
                    "lat": "19.8762",
                    "lon": "75.3600",
                }
            ],
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    r1 = client.get("/api/v1/locations/search?q=CIDCO&limit=5")
    r2 = client.get("/api/v1/locations/search?q=CIDCO&limit=5")
    assert r1.status_code == 200 and r2.status_code == 200
    assert r1.json()["cached"] is False
    assert r2.json()["cached"] is True
    assert call_count == 1


def test_location_search_no_results_and_invalid_coords_filtered(monkeypatch):
    async def mock_get(self, url, params=None, headers=None):
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json=[
                {
                    "place_id": "bad",
                    "display_name": "Broken Coords Place",
                    "lat": "999.0",
                    "lon": "75.3",
                }
            ],
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    res = client.get("/api/v1/locations/search?q=NowherePlace")
    assert res.status_code == 200
    assert res.json()["total_results"] == 0
    assert res.json()["results"] == []


def test_location_search_validation_and_error_handling(monkeypatch):
    assert client.get("/api/v1/locations/search?q=A").status_code == 422

    async def mock_rate_limit(self, url, params=None, headers=None):
        return httpx.Response(429, json={"error": "rate limited"})

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_rate_limit)
    assert client.get("/api/v1/locations/search?q=CIDCO").status_code == 429

    async def mock_network_error(self, url, params=None, headers=None):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx.AsyncClient, "get", mock_network_error)
    assert client.get("/api/v1/locations/search?q=Railway").status_code == 503
