import asyncio
from dataclasses import dataclass
from threading import Lock
import time
import httpx


class LocationValidationError(Exception):
    """Raised when an origin or destination cannot be validated or resolved."""


class GeocodingUnavailableError(Exception):
    """Raised when the external geocoding service is unreachable or fails."""


class GeocodingRateLimitError(Exception):
    """Raised when the external geocoding service returns HTTP 429."""


@dataclass(frozen=True)
class ResolvedLocation:
    label: str
    lat: float
    lon: float
    resolution_source: str
    data_status: str  # "verified" | "estimated" | "user_provided"


@dataclass(frozen=True)
class LocationSuggestionResult:
    place_id: str
    display_name: str
    short_name: str
    latitude: float
    longitude: float
    category: str | None
    place_type: str | None
    source: str = "OpenStreetMap Nominatim"
    data_status: str = "estimated"


# Approximate bounding box around Chhatrapati Sambhajinagar for local search bias
CITY_VIEWBOX = "75.20,20.02,75.48,19.75"

_SEARCH_CACHE: dict[tuple[str, int], tuple[float, list[LocationSuggestionResult]]] = {}
_CACHE_LOCK = Lock()
_CACHE_TTL_SECONDS = 300.0
_CACHE_MAX_ENTRIES = 200

_NOMINATIM_LOCK = asyncio.Lock()
_LAST_NOMINATIM_CALL_AT = 0.0
_MIN_NOMINATIM_INTERVAL_SECONDS = 1.0


def clear_location_search_cache() -> None:
    global _LAST_NOMINATIM_CALL_AT
    with _CACHE_LOCK:
        _SEARCH_CACHE.clear()
    _LAST_NOMINATIM_CALL_AT = 0.0


async def _nominatim_get(
    url: str,
    *,
    params: dict[str, str],
    timeout_seconds: float,
) -> httpx.Response:
    """Shared Nominatim HTTP GET with minimum 1.0s spacing across geocoding & search."""
    global _LAST_NOMINATIM_CALL_AT
    headers = {"User-Agent": "SAARTHI-Urban-Mobility/0.1"}

    async with _NOMINATIM_LOCK:
        now = time.monotonic()
        wait_seconds = _MIN_NOMINATIM_INTERVAL_SECONDS - (now - _LAST_NOMINATIM_CALL_AT)
        if wait_seconds > 0 and _LAST_NOMINATIM_CALL_AT > 0:
            await asyncio.sleep(wait_seconds)
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            response = await client.get(url, params=params, headers=headers)
        _LAST_NOMINATIM_CALL_AT = time.monotonic()
        return response


def _priority_score(display_name: str) -> int:
    lowered = display_name.lower()
    if "sambhajinagar" in lowered or "aurangabad" in lowered:
        return 0
    if "maharashtra" in lowered:
        return 1
    return 2


async def search_locations(
    query: str,
    *,
    nominatim_base_url: str,
    timeout_seconds: float,
    limit: int = 5,
) -> tuple[list[LocationSuggestionResult], bool]:
    """Search real geographic locations via Nominatim with local bias and TTL caching."""
    cleaned = query.strip()
    if len(cleaned) < 2:
        raise LocationValidationError("Search query must be at least 2 characters.")

    cache_key = (cleaned.lower(), limit)
    now = time.monotonic()
    with _CACHE_LOCK:
        cached_entry = _SEARCH_CACHE.get(cache_key)
        if cached_entry and (now - cached_entry[0]) < _CACHE_TTL_SECONDS:
            return cached_entry[1], True

    url = f"{nominatim_base_url.rstrip('/')}/search"
    params = {
        "q": cleaned,
        "format": "jsonv2",
        "limit": str(limit),
        "viewbox": CITY_VIEWBOX,
        "bounded": "0",
        "countrycodes": "in",
        "addressdetails": "1",
    }
    try:
        response = await _nominatim_get(
            url,
            params=params,
            timeout_seconds=timeout_seconds,
        )
        if response.status_code == 429:
            raise GeocodingRateLimitError(
                "Geocoding provider rate limit reached. Please retry shortly."
            )
        response.raise_for_status()
        raw_results = response.json()
    except GeocodingRateLimitError:
        raise
    except (httpx.HTTPError, ValueError) as exc:
        raise GeocodingUnavailableError(
            f"External geocoding service unavailable ({exc.__class__.__name__})."
        ) from exc

    if not isinstance(raw_results, list):
        raise GeocodingUnavailableError("Unexpected response format from geocoding provider.")

    suggestions: list[LocationSuggestionResult] = []
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        try:
            lat_f = float(item["lat"])
            lon_f = float(item["lon"])
            validate_coordinates(lat_f, lon_f, cleaned)
        except (KeyError, TypeError, ValueError, LocationValidationError):
            continue

        display_name = str(item.get("display_name") or "").strip()
        if not display_name:
            continue
        short_name = str(item.get("name") or "").strip() or display_name.split(",")[0].strip()

        suggestions.append(
            LocationSuggestionResult(
                place_id=str(item.get("place_id") or f"{lat_f},{lon_f}"),
                display_name=display_name,
                short_name=short_name,
                latitude=lat_f,
                longitude=lon_f,
                category=str(item["category"]) if item.get("category") else None,
                place_type=str(item["type"]) if item.get("type") else None,
            )
        )

    suggestions.sort(key=lambda s: _priority_score(s.display_name))

    with _CACHE_LOCK:
        if len(_SEARCH_CACHE) >= _CACHE_MAX_ENTRIES:
            oldest_key = min(_SEARCH_CACHE, key=lambda k: _SEARCH_CACHE[k][0])
            _SEARCH_CACHE.pop(oldest_key, None)
        _SEARCH_CACHE[cache_key] = (now, suggestions)

    return suggestions, False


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
    try:
        response = await _nominatim_get(
            url,
            params=params,
            timeout_seconds=timeout_seconds,
        )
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
