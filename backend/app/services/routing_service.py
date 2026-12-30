from dataclasses import dataclass
from typing import Any
import httpx

from app.services.location_service import ResolvedLocation


class RoutingUnavailableError(Exception):
    """Raised when OSRM cannot be reached or returns an invalid response."""


@dataclass(frozen=True)
class OsrmRouteCandidate:
    route_index: int
    distance_meters: float
    duration_seconds: float
    geometry: dict[str, Any] | None
    profile: str


async def fetch_osrm_road_routes(
    origin: ResolvedLocation,
    destination: ResolvedLocation,
    *,
    osrm_base_url: str,
    timeout_seconds: float,
) -> list[OsrmRouteCandidate]:
    """Fetch estimated road routes from OSRM (driving profile only)."""
    coords = f"{origin.lon},{origin.lat};{destination.lon},{destination.lat}"
    url = f"{osrm_base_url.rstrip('/')}/route/v1/driving/{coords}"
    params = {
        "overview": "full",
        "geometries": "geojson",
        "alternatives": "true",
        "steps": "false",
    }

    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RoutingUnavailableError(
            f"OSRM routing service unavailable ({exc.__class__.__name__})."
        ) from exc

    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise RoutingUnavailableError(
            "OSRM returned no valid road route between the selected coordinates."
        )

    candidates: list[OsrmRouteCandidate] = []
    for idx, route in enumerate(payload["routes"][:3], start=1):
        candidates.append(
            OsrmRouteCandidate(
                route_index=idx,
                distance_meters=float(route["distance"]),
                duration_seconds=float(route["duration"]),
                geometry=route.get("geometry"),
                profile="driving",
            )
        )
    return candidates
