from dataclasses import dataclass
import httpx


class LocationValidationError(Exception):
    """Raised when an origin or destination cannot be validated or resolved."""


class GeocodingUnavailableError(Exception):
    """Raised when the external geocoding service is unreachable or fails."""


@dataclass(frozen=True)
class ResolvedLocation:
    label: str
    lat: float
    lon: float
    resolution_source: str
    data_status: str  # "verified" | "estimated" | "user_provided"


# Approximate bounding box around Chhatrapati Sambhajinagar for local search bias
CITY_VIEWBOX = "75.20,20.02,75.48,19.75"


def validate_coordinates(lat: float, lon: float, label: str) -> None:
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
        raise LocationValidationError(
            f"Invalid coordinates for '{label}': lat={lat}, lon={lon}."
        )


async def resolve_location(
    raw_location: str | dict[str, object],
    *,
    nominatim_base_url: str,
    timeout_seconds: float,
) -> ResolvedLocation:
    """Resolve a location string or explicit coordinate payload."""
    if isinstance(raw_location, dict):
        name = str(raw_location.get("name", "")).strip()
        lat = raw_location.get("lat")
        lon = raw_location.get("lon")
        if not name:
            raise LocationValidationError("Location name cannot be empty.")
        if lat is None or lon is None:
            return await _geocode_name(
                name,
                nominatim_base_url=nominatim_base_url,
                timeout_seconds=timeout_seconds,
            )
        lat_f = float(lat)  # type: ignore[arg-type]
        lon_f = float(lon)  # type: ignore[arg-type]
        validate_coordinates(lat_f, lon_f, name)
        return ResolvedLocation(
            label=name,
            lat=lat_f,
            lon=lon_f,
            resolution_source="Client-provided coordinates",
            data_status="estimated",
        )

    cleaned = raw_location.strip()
    if len(cleaned) < 2:
        raise LocationValidationError(
            "Location name must be at least 2 characters."
        )
    return await _geocode_name(
        cleaned,
        nominatim_base_url=nominatim_base_url,
        timeout_seconds=timeout_seconds,
    )


async def _geocode_name(
    query: str,
    *,
    nominatim_base_url: str,
    timeout_seconds: float,
) -> ResolvedLocation:
    url = f"{nominatim_base_url.rstrip('/')}/search"
    params = {
        "q": f"{query}, Chhatrapati Sambhajinagar, Maharashtra, India",
        "format": "jsonv2",
        "limit": "1",
        "viewbox": CITY_VIEWBOX,
        "bounded": "0",
    }
    headers = {"User-Agent": "SAARTHI-Urban-Mobility/0.1"}

    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.get(url, params=params, headers=headers)
            response.raise_for_status()
            results = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise GeocodingUnavailableError(
            f"External geocoding service unavailable ({exc.__class__.__name__})."
        ) from exc

    if not results:
        raise LocationValidationError(
            f"Unrecognised location: '{query}'. Provide a clearer landmark in "
            "Chhatrapati Sambhajinagar or supply explicit lat/lon coordinates."
        )

    top = results[0]
    lat_f = float(top["lat"])
    lon_f = float(top["lon"])
    validate_coordinates(lat_f, lon_f, query)

    return ResolvedLocation(
        label=query,
        lat=lat_f,
        lon=lon_f,
        resolution_source="OpenStreetMap Nominatim",
        data_status="estimated",
    )
