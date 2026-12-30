from sqlalchemy.orm import Session

from app.database import get_settings
from app.schemas import JourneyOption, JourneyPlanRequest, JourneyPlanResponse
from app.services.accessibility_service import evaluate_accessibility
from app.services.comparison_service import compare_and_rank_journeys
from app.services.location_service import (
    GeocodingUnavailableError,
    LocationValidationError,
    resolve_location,
)
from app.services.routing_service import (
    RoutingUnavailableError,
    fetch_osrm_road_routes,
)


async def plan_journey(
    payload: JourneyPlanRequest,
    db: Session,
) -> tuple[JourneyPlanResponse, int]:
    """Orchestrate location validation, OSRM routing, accessibility & comparison."""
    settings = get_settings()
    origin_input = (
        payload.origin.model_dump()
        if hasattr(payload.origin, "model_dump")
        else str(payload.origin)
    )
    dest_input = (
        payload.destination.model_dump()
        if hasattr(payload.destination, "model_dump")
        else str(payload.destination)
    )

    origin_label = (
        payload.origin.name
        if hasattr(payload.origin, "name")
        else str(payload.origin)
    )
    dest_label = (
        payload.destination.name
        if hasattr(payload.destination, "name")
        else str(payload.destination)
    )

    try:
        resolved_origin = await resolve_location(
            origin_input,
            nominatim_base_url=settings.nominatim_base_url,
            timeout_seconds=settings.routing_timeout_seconds,
        )
        resolved_dest = await resolve_location(
            dest_input,
            nominatim_base_url=settings.nominatim_base_url,
            timeout_seconds=settings.routing_timeout_seconds,
        )
    except LocationValidationError as exc:
        return (
            JourneyPlanResponse(
                success=False,
                origin=origin_label,
                destination=dest_label,
                journeys=[],
                recommended_journey=None,
                data_sources=[],
                warnings=[str(exc)],
                message="Invalid or unrecognised location.",
            ),
            422,
        )
    except GeocodingUnavailableError as exc:
        return (
            JourneyPlanResponse(
                success=False,
                origin=origin_label,
                destination=dest_label,
                journeys=[],
                recommended_journey=None,
                data_sources=["OpenStreetMap Nominatim (unavailable)"],
                warnings=[
                    str(exc),
                    "Supply explicit lat/lon coordinates or retry when geocoding is reachable.",
                ],
                message="External geocoding service is unavailable.",
            ),
            503,
        )

    accessibility_eval = evaluate_accessibility(
        db,
        origin_name=resolved_origin.label,
        destination_name=resolved_dest.label,
        wheelchair_requested=payload.accessibility_requirements.wheelchair,
        avoid_stairs_requested=payload.accessibility_requirements.avoid_stairs,
        minimize_walking_requested=payload.accessibility_requirements.minimize_walking,
    )

    try:
        candidates = await fetch_osrm_road_routes(
            resolved_origin,
            resolved_dest,
            osrm_base_url=settings.osrm_base_url,
            timeout_seconds=settings.routing_timeout_seconds,
        )
    except RoutingUnavailableError as exc:
        return (
            JourneyPlanResponse(
                success=False,
                origin=resolved_origin.label,
                destination=resolved_dest.label,
                journeys=[],
                recommended_journey=None,
                data_sources=[
                    resolved_origin.resolution_source,
                    "OSRM Road Routing (unavailable)",
                ],
                warnings=[
                    str(exc),
                    "No route geometry or travel times were fabricated.",
                    *accessibility_eval.warnings,
                ],
                message="External road-routing service is unavailable.",
            ),
            503,
        )

    ranked, recommended, comparison_warnings = compare_and_rank_journeys(
        candidates,
        travel_preference=payload.travel_preference,
        budget_preference=payload.budget_preference,
        accessibility=accessibility_eval,
    )

    journey_models = [
        JourneyOption(
            journey_id=j.journey_id,
            label=j.label,
            transport_modes=j.transport_modes,
            estimated_duration_min=j.estimated_duration_min,
            distance_km=j.distance_km,
            estimated_cost=j.estimated_cost,
            walking_distance_m=j.walking_distance_m,
            accessibility=j.accessibility,
            data_verification_status=j.data_verification_status,
            source=j.source,
            geometry=j.geometry,
        )
        for j in ranked
    ]

    strict_a11y_requested = (
        payload.travel_preference in ("most_accessible", "accessibility")
        or payload.accessibility_requirements.wheelchair
        or payload.accessibility_requirements.avoid_stairs
    )

    if (
        strict_a11y_requested
        and accessibility_eval.assessment_result != "suitable_based_on_verified_data"
    ):
        recommended_model = None
        all_warnings = [
            *comparison_warnings,
            *accessibility_eval.warnings,
            (
                "No journey is recommended as accessible because verified "
                "wheelchair or step-free data is unavailable or unsuitable."
            ),
        ]
    else:
        recommended_model = journey_models[0] if recommended and journey_models else None
        all_warnings = [*comparison_warnings, *accessibility_eval.warnings]
    data_sources = list(
        dict.fromkeys(
            [
                resolved_origin.resolution_source,
                resolved_dest.resolution_source,
                "OSRM Road Routing (estimated driving)",
                "PostgreSQL Accessibility Records",
            ]
        )
    )

    return (
        JourneyPlanResponse(
            success=True,
            origin=resolved_origin.label,
            destination=resolved_dest.label,
            journeys=journey_models,
            recommended_journey=recommended_model,
            data_sources=data_sources,
            warnings=all_warnings,
            message="Estimated road-routing options retrieved (public transit schedules unavailable).",
        ),
        200,
    )
