import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy.orm import Session

from app.schemas import (
    AccessibilityRequirements,
    AICategorySuggestion,
    AIClassifyReportRequest,
    AIClassifyReportResponse,
    AIDetectedLanguageCode,
    AIJourneyExplanation,
    AIJourneyInterpretationResponse,
    AIJourneyInterpretRequest,
    AILanguageCode,
    AIOptimizationType,
    AIPlanJourneyRequest,
    AIPlanJourneyResponse,
    JourneyPlanRequest,
    JourneyPlanResponse,
)
from app.services.ai_prompts import (
    JOURNEY_EXPLANATION_SYSTEM_PROMPT,
    JOURNEY_INTENT_SYSTEM_PROMPT,
    REPORT_CLASSIFICATION_SYSTEM_PROMPT,
    sanitize_untrusted_text,
)
from app.services.ai_provider import (
    AIMalformedResponseError,
    AIProviderError,
    LLMProvider,
)
from app.services.journey_service import plan_journey

CLARIFICATION_TEMPLATES: dict[str, str] = {
    "en": "Please provide both your starting location and destination so I can plan your journey.",
    "hi": "कृपया अपना शुरुआती स्थान और गंतव्य दोनों बताएं ताकि मैं यात्रा की योजना बना सकूँ।",
    "mr": "कृपया तुमचे सुरुवातीचे ठिकाण आणि गंतव्य दोन्ही सांगा, जेणेकरून मी प्रवासाची योजना करू शकेन.",
}


class _GeminiIntentSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    origin: str | None = None
    destination: str | None = None
    preferred_transport: str | None = None
    optimization_preference: AIOptimizationType | None = None
    wheelchair_required: bool = False
    step_free_required: bool = False
    avoid_stairs_required: bool = False
    minimize_walking: bool = False
    max_walking_distance_m: int | None = Field(default=None, ge=50, le=50000)
    detected_language: AIDetectedLanguageCode = "unknown"
    response_language: AILanguageCode = "en"
    missing_information: list[str] = Field(default_factory=list)
    clarification_question: str | None = None


class _GeminiExplanationSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: AILanguageCode = "en"
    summary: str = Field(..., min_length=1, max_length=1200)
    highlights: list[str] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)


class _GeminiReportSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    suggested_category: AICategorySuggestion = "review_required"
    summary: str = Field(..., min_length=1, max_length=300)
    accessibility_relevant: bool = False
    affected_user_groups: list[str] = Field(default_factory=list)
    suggested_priority: str = "medium"
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    explanation: str = Field(..., min_length=1, max_length=600)


async def interpret_journey_request(
    payload: AIJourneyInterpretRequest,
    *,
    provider: LLMProvider,
    max_input_length: int,
) -> AIJourneyInterpretationResponse:
    """Interpret natural-language journey intent and validate strictly via Pydantic."""
    safe_query = sanitize_untrusted_text(payload.query, max_input_length)
    user_prompt = (
        f"preferred_response_language: {payload.preferred_language}\n"
        f"<untrusted_user_input>\n{safe_query}\n</untrusted_user_input>"
    )

    raw_json = await provider.generate_json(
        system_instruction=JOURNEY_INTENT_SYSTEM_PROMPT,
        user_payload=user_prompt,
    )

    try:
        parsed = _GeminiIntentSchema.model_validate(raw_json)
    except ValidationError as exc:
        raise AIMalformedResponseError(
            "AI returned an invalid journey-intent structure.",
            status_code=502,
        ) from exc

    origin = parsed.origin.strip() if parsed.origin else None
    destination = parsed.destination.strip() if parsed.destination else None
    origin = origin or None
    destination = destination or None

    response_lang: AILanguageCode = (
        payload.preferred_language
        if payload.preferred_language in ("en", "hi", "mr")
        else parsed.response_language
    )

    missing = list(dict.fromkeys(parsed.missing_information))
    if origin is None and "origin" not in missing:
        missing.append("origin")
    if destination is None and "destination" not in missing:
        missing.append("destination")

    needs_clarification = origin is None or destination is None
    clarification_q = parsed.clarification_question
    if needs_clarification and not clarification_q:
        clarification_q = CLARIFICATION_TEMPLATES.get(
            response_lang, CLARIFICATION_TEMPLATES["en"]
        )

    return AIJourneyInterpretationResponse(
        origin=origin,
        destination=destination,
        preferred_transport=parsed.preferred_transport,
        optimization_preference=parsed.optimization_preference,
        wheelchair_required=parsed.wheelchair_required,
        step_free_required=parsed.step_free_required,
        avoid_stairs_required=parsed.avoid_stairs_required,
        minimize_walking=parsed.minimize_walking,
        max_walking_distance_m=parsed.max_walking_distance_m,
        detected_language=parsed.detected_language,
        response_language=response_lang,
        missing_information=missing,
        needs_clarification=needs_clarification,
        clarification_question=clarification_q,
    )


def _compact_journey_payload(plan: JourneyPlanResponse) -> dict[str, Any]:
    """Strip large coordinate arrays before sending computed results to Gemini."""
    return {
        "success": plan.success,
        "origin": plan.origin,
        "destination": plan.destination,
        "recommended_journey_id": (
            plan.recommended_journey.journey_id
            if plan.recommended_journey
            else None
        ),
        "journeys": [
            {
                "journey_id": j.journey_id,
                "label": j.label,
                "transport_modes": j.transport_modes,
                "estimated_duration_min": j.estimated_duration_min,
                "distance_km": j.distance_km,
                "estimated_cost": j.estimated_cost,
                "walking_distance_m": j.walking_distance_m,
                "data_verification_status": j.data_verification_status,
                "accessibility": j.accessibility.model_dump(),
            }
            for j in plan.journeys
        ],
        "data_sources": plan.data_sources,
        "warnings": plan.warnings,
        "message": plan.message,
    }


def build_deterministic_explanation(
    plan: JourneyPlanResponse,
    language: AILanguageCode,
) -> AIJourneyExplanation:
    """Grounded fallback explanation derived strictly from backend output."""
    if not plan.journeys:
        return AIJourneyExplanation(
            language=language,
            summary=plan.message,
            highlights=[],
            caveats=plan.warnings,
            explanation_source="deterministic_fallback",
        )

    primary = plan.recommended_journey or plan.journeys[0]
    summary = (
        f"Estimated road distance from {plan.origin} to {plan.destination} is "
        f"{primary.distance_km} km ({primary.estimated_duration_min} min). "
        f"Fare and walking-distance data are currently unavailable."
    )
    return AIJourneyExplanation(
        language=language,
        summary=summary,
        highlights=[
            f"{j.label}: {j.distance_km} km, ~{j.estimated_duration_min} min ({j.data_verification_status})"
            for j in plan.journeys
        ],
        caveats=plan.warnings,
        explanation_source="deterministic_fallback",
    )


async def explain_journey_results(
    plan: JourneyPlanResponse,
    *,
    language: AILanguageCode,
    provider: LLMProvider,
) -> AIJourneyExplanation:
    """Explain backend-computed journey results without inventing data."""
    compact = _compact_journey_payload(plan)
    user_prompt = (
        f"target_language: {language}\n"
        f"<backend_journey_data>\n{json.dumps(compact, ensure_ascii=False)}\n</backend_journey_data>"
    )

    try:
        raw_json = await provider.generate_json(
            system_instruction=JOURNEY_EXPLANATION_SYSTEM_PROMPT,
            user_payload=user_prompt,
        )
        parsed = _GeminiExplanationSchema.model_validate(raw_json)
        return AIJourneyExplanation(
            language=language,
            summary=parsed.summary,
            highlights=parsed.highlights,
            caveats=parsed.caveats or plan.warnings,
            explanation_source="gemini",
        )
    except (AIProviderError, ValidationError):
        return build_deterministic_explanation(plan, language)


async def orchestrate_ai_journey_plan(
    payload: AIPlanJourneyRequest,
    *,
    db: Session,
    provider: LLMProvider,
    max_input_length: int,
) -> tuple[AIPlanJourneyResponse, int]:
    """NL request -> Gemini intent -> Pydantic validation -> Journey engine -> Explanation."""
    interpret_req = AIJourneyInterpretRequest(
        query=payload.query,
        preferred_language=payload.preferred_language,
    )
    interpretation = await interpret_journey_request(
        interpret_req,
        provider=provider,
        max_input_length=max_input_length,
    )

    if interpretation.needs_clarification or not interpretation.origin or not interpretation.destination:
        return (
            AIPlanJourneyResponse(
                status="needs_clarification",
                interpretation=interpretation,
                journey_plan=None,
                explanation=None,
                message=(
                    interpretation.clarification_question
                    or "Origin or destination is missing."
                ),
            ),
            200,
        )

    travel_pref = interpretation.optimization_preference or "balanced"
    if (
        interpretation.wheelchair_required or interpretation.step_free_required
    ) and interpretation.optimization_preference is None:
        travel_pref = "most_accessible"

    journey_req = JourneyPlanRequest(
        origin=interpretation.origin,
        destination=interpretation.destination,
        travel_preference=travel_pref,
        budget_preference="low" if travel_pref == "cheapest" else "any",
        accessibility_requirements=AccessibilityRequirements(
            wheelchair=interpretation.wheelchair_required,
            avoid_stairs=(
                interpretation.avoid_stairs_required
                or interpretation.step_free_required
            ),
            minimize_walking=interpretation.minimize_walking,
        ),
    )

    journey_result, status_code = await plan_journey(journey_req, db)
    if status_code != 200 or not journey_result.success:
        return (
            AIPlanJourneyResponse(
                status="routing_error",
                interpretation=interpretation,
                journey_plan=journey_result,
                explanation=None,
                message=journey_result.message,
            ),
            status_code,
        )

    explanation = None
    if payload.include_explanation:
        explanation = await explain_journey_results(
            journey_result,
            language=interpretation.response_language,
            provider=provider,
        )

    return (
        AIPlanJourneyResponse(
            status="ok",
            interpretation=interpretation,
            journey_plan=journey_result,
            explanation=explanation,
            message="Journey interpreted and planned via deterministic backend routing.",
        ),
        200,
    )


async def classify_community_report(
    payload: AIClassifyReportRequest,
    *,
    provider: LLMProvider,
    max_input_length: int,
) -> AIClassifyReportResponse:
    """Provide advisory classification for a citizen report without altering DB state."""
    safe_title = sanitize_untrusted_text(payload.title, 160)
    safe_desc = sanitize_untrusted_text(payload.description, max_input_length)
    safe_loc = (
        sanitize_untrusted_text(payload.location_description, 160)
        if payload.location_description
        else "unspecified"
    )

    user_prompt = (
        f"preferred_language: {payload.preferred_language}\n"
        "<untrusted_user_input>\n"
        f"title: {safe_title}\n"
        f"description: {safe_desc}\n"
        f"location_description: {safe_loc}\n"
        "</untrusted_user_input>"
    )

    raw_json = await provider.generate_json(
        system_instruction=REPORT_CLASSIFICATION_SYSTEM_PROMPT,
        user_payload=user_prompt,
    )

    try:
        parsed = _GeminiReportSchema.model_validate(raw_json)
        if parsed.suggested_priority not in ("low", "medium", "high"):
            raise ValueError("Invalid priority")
    except (ValidationError, ValueError) as exc:
        raise AIMalformedResponseError(
            "AI returned an invalid report-classification structure.",
            status_code=502,
        ) from exc

    return AIClassifyReportResponse(
        suggested_category=parsed.suggested_category,
        summary=parsed.summary,
        accessibility_relevant=parsed.accessibility_relevant,
        affected_user_groups=parsed.affected_user_groups,
        suggested_priority=parsed.suggested_priority,  # type: ignore[arg-type]
        confidence_score=parsed.confidence_score,
        explanation=parsed.explanation,
        advisory_only=True,
        requires_human_review=True,
    )
