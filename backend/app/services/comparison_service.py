from dataclasses import dataclass
from typing import Any

from app.services.accessibility_service import AccessibilityEvaluation
from app.services.routing_service import OsrmRouteCandidate


@dataclass(frozen=True)
class ComparedJourney:
    journey_id: str
    label: str
    transport_modes: list[str]
    estimated_duration_min: float
    distance_km: float
    estimated_cost: dict[str, Any] | None
    walking_distance_m: float | None
    accessibility: dict[str, Any]
    data_verification_status: str
    source: str
    geometry: dict[str, Any] | None
    score: float


def compare_and_rank_journeys(
    candidates: list[OsrmRouteCandidate],
    *,
    travel_preference: str,
    budget_preference: str,
    accessibility: AccessibilityEvaluation,
) -> tuple[list[ComparedJourney], ComparedJourney | None, list[str]]:
    """Score and rank road-routing candidates honestly without inventing fares."""
    warnings: list[str] = []

    if not candidates:
        return [], None, warnings

    if travel_preference == "cheapest" or budget_preference == "low":
        warnings.append(
            "Verified public-transport and auto-rickshaw fare tables are not "
            "onboarded yet; estimated_cost is null and cost-based ranking "
            "cannot distinguish options."
        )

    warnings.append(
        "OSRM provides road-driving distance and duration estimates only—not "
        "public bus schedules or real-time transit availability."
    )

    compared: list[ComparedJourney] = []
    for candidate in candidates:
        duration_min = round(candidate.duration_seconds / 60.0, 1)
        distance_km = round(candidate.distance_meters / 1000.0, 2)

        # Scoring respects preference cleanly without fabricating missing fields
        if travel_preference == "fastest":
            score = duration_min
        elif travel_preference in ("most_accessible", "accessibility"):
            a11y_penalty = (
                0.0
                if accessibility.assessment_result
                == "suitable_based_on_verified_data"
                else 100.0
            )
            score = duration_min + distance_km * 2.0 + a11y_penalty
        elif travel_preference == "cheapest":
            # Without fare tables, shorter distance is the only honest proxy
            score = distance_km * 10.0 + duration_min * 0.2
        else:  # balanced
            score = duration_min * 0.7 + distance_km * 1.5

        label = (
            "Primary Road Estimate"
            if candidate.route_index == 1
            else f"Alternate Road Estimate {candidate.route_index}"
        )

        compared.append(
            ComparedJourney(
                journey_id=f"osrm-road-{candidate.route_index}",
                label=label,
                transport_modes=["road_estimate"],
                estimated_duration_min=duration_min,
                distance_km=distance_km,
                estimated_cost=None,
                walking_distance_m=None,
                accessibility={
                    "verification_status": accessibility.verification_status,
                    "assessment_result": accessibility.assessment_result,
                    "wheelchair_accessible": accessibility.wheelchair_accessible,
                    "step_free_access": accessibility.step_free_access,
                    "has_seating": accessibility.has_seating,
                    "tactile_paving": accessibility.tactile_paving,
                    "notes": accessibility.notes,
                },
                data_verification_status="estimated",
                source="OSRM Road Routing (driving profile)",
                geometry=candidate.geometry,
                score=round(score, 2),
            )
        )

    ranked = sorted(compared, key=lambda item: item.score)
    recommended = ranked[0] if ranked else None
    return ranked, recommended, warnings
