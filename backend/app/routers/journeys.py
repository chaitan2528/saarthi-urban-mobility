from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db, get_settings
from app.dependencies import AuthContext, current_auth_dependency
from app.schemas import (
    JourneyPlanRequest,
    JourneyPlanResponse,
    ModuleStatusResponse,
    ProviderInfo,
    ProvidersResponse,
)
from app.services.journey_service import plan_journey

router = APIRouter(prefix="/api/v1/journeys", tags=["Journeys"])


@router.post(
    "/plan",
    response_model=JourneyPlanResponse,
    summary="Plan and compare journeys between origin and destination",
)
async def create_journey_plan(
    payload: JourneyPlanRequest,
    response: Response,
    db: Session = Depends(get_db),
    _: AuthContext = Depends(current_auth_dependency),
) -> JourneyPlanResponse:
    """Validate locations, query OSRM road estimates, evaluate accessibility, and compare options."""
    result, status_code = await plan_journey(payload, db)
    response.status_code = status_code
    return result


@router.get("/status", response_model=ModuleStatusResponse)
def journeys_status() -> ModuleStatusResponse:
    return ModuleStatusResponse(
        module="journeys",
        status="active_road_estimates_only",
        message=(
            "Journey planning supports location validation, OSRM road distance/duration "
            "estimates, accessibility database checks, and preference-based comparison. "
            "Public transit GTFS schedules and fare tables are not yet onboarded."
        ),
    )


@router.get(
    "/providers",
    response_model=ProvidersResponse,
    summary="List available routing and transit data providers",
)
def list_journey_providers() -> ProvidersResponse:
    settings = get_settings()
    return ProvidersResponse(
        city="Chhatrapati Sambhajinagar, Maharashtra, India",
        providers=[
            ProviderInfo(
                name="OpenStreetMap Nominatim",
                category="geocoding",
                status="configured",
                data_reliability="estimated",
                description=(
                    f"Resolves location names to coordinates ({settings.nominatim_base_url})."
                ),
            ),
            ProviderInfo(
                name="OSRM Road Routing",
                category="road_routing",
                status="configured",
                data_reliability="estimated",
                description=(
                    f"Calculates road driving distance, duration, and GeoJSON geometry "
                    f"({settings.osrm_base_url}). Not a public transit timetable."
                ),
            ),
            ProviderInfo(
                name="PostgreSQL Accessibility Records",
                category="accessibility",
                status="configured",
                data_reliability="verified_when_recorded",
                description=(
                    "Queries recorded accessibility_info rows; unrecorded locations "
                    "explicitly return unknown/unverified."
                ),
            ),
            ProviderInfo(
                name="Public Transit GTFS & Fare Tables",
                category="public_transit",
                status="unavailable",
                data_reliability="unavailable",
                description=(
                    "Official local bus schedules, stops, and verified fare charts are "
                    "not yet onboarded; estimated_cost remains null."
                ),
            ),
        ],
    )
