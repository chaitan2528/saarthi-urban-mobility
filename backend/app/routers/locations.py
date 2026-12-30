from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.database import get_settings
from app.dependencies import current_auth_dependency
from app.schemas import LocationSearchResponse, LocationSuggestion
from app.services.location_service import (
    GeocodingRateLimitError,
    GeocodingUnavailableError,
    LocationValidationError,
    search_locations,
)
from app.services.rate_limiter import SlidingWindowRateLimiter, get_client_ip

router = APIRouter(prefix="/api/v1/locations", tags=["Locations"])


@lru_cache
def get_location_rate_limiter() -> SlidingWindowRateLimiter:
    return SlidingWindowRateLimiter(max_requests=30, window_seconds=60)


def enforce_location_rate_limit(
    request: Request,
    limiter: SlidingWindowRateLimiter = Depends(get_location_rate_limiter),
) -> None:
    limiter.check(get_client_ip(request))


@router.get(
    "/search",
    response_model=LocationSearchResponse,
    summary="Search real geographic locations for autocomplete",
)
async def search_location_suggestions(
    q: str = Query(..., min_length=2, max_length=160, description="Partial place name or address"),
    limit: int = Query(default=5, ge=1, le=10),
    _: None = Depends(enforce_location_rate_limit),
    __: object = Depends(current_auth_dependency),
) -> LocationSearchResponse:
    """Query OpenStreetMap Nominatim with Chhatrapati Sambhajinagar bias and return selectable matches."""
    settings = get_settings()
    try:
        items, cached = await search_locations(
            q,
            nominatim_base_url=settings.nominatim_base_url,
            timeout_seconds=settings.routing_timeout_seconds,
            limit=limit,
        )
    except LocationValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except GeocodingRateLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except GeocodingUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return LocationSearchResponse(
        query=q.strip(),
        total_results=len(items),
        cached=cached,
        source="OpenStreetMap Nominatim",
        results=[
            LocationSuggestion(
                place_id=item.place_id,
                display_name=item.display_name,
                short_name=item.short_name,
                latitude=item.latitude,
                longitude=item.longitude,
                category=item.category,
                place_type=item.place_type,
                source=item.source,
                data_status="estimated",
            )
            for item in items
        ],
    )
