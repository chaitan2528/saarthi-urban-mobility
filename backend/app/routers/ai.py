from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.database import get_db, get_settings
from app.dependencies import AuthContext, current_auth_dependency
from app.schemas import (
    AIClassifyReportRequest,
    AIClassifyReportResponse,
    AIJourneyInterpretationResponse,
    AIJourneyInterpretRequest,
    AIPlanJourneyRequest,
    AIPlanJourneyResponse,
    AIStatusResponse,
)
from app.services.ai_provider import (
    AIProviderError,
    GeminiRestProvider,
    LLMProvider,
)
from app.services.ai_service import (
    classify_community_report,
    interpret_journey_request,
    orchestrate_ai_journey_plan,
)
from app.services.rate_limiter import SlidingWindowRateLimiter, get_client_ip

router = APIRouter(prefix="/api/v1/ai", tags=["AI Assistant"])


@lru_cache
def get_ai_rate_limiter() -> SlidingWindowRateLimiter:
    settings = get_settings()
    return SlidingWindowRateLimiter(
        max_requests=settings.ai_rate_limit_per_minute,
        window_seconds=60,
    )


def enforce_ai_rate_limit(
    request: Request,
    limiter: SlidingWindowRateLimiter = Depends(get_ai_rate_limiter),
) -> None:
    limiter.check(get_client_ip(request))


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    return GeminiRestProvider(
        api_key=settings.gemini_api_key,
        model=settings.gemini_model,
        base_url=settings.gemini_base_url,
        timeout_seconds=settings.gemini_timeout_seconds,
    )


@router.get("/status", response_model=AIStatusResponse)
def ai_status() -> AIStatusResponse:
    settings = get_settings()
    configured = bool(settings.gemini_api_key.strip())
    return AIStatusResponse(
        module="ai",
        status="configured" if configured else "unconfigured",
        provider="google_gemini",
        model=settings.gemini_model,
        supported_languages=["en", "hi", "mr"],
        rate_limit_per_minute=settings.ai_rate_limit_per_minute,
        max_input_length=settings.ai_max_input_length,
        message=(
            "Gemini assistant is configured on the backend."
            if configured
            else "GEMINI_API_KEY is not set; AI endpoints will return 503 until configured."
        ),
    )


@router.post(
    "/interpret-journey",
    response_model=AIJourneyInterpretationResponse,
    dependencies=[Depends(enforce_ai_rate_limit)],
    summary="Extract structured journey preferences from natural language",
)
async def interpret_journey_endpoint(
    payload: AIJourneyInterpretRequest,
    provider: LLMProvider = Depends(get_llm_provider),
    _: AuthContext = Depends(current_auth_dependency),
) -> AIJourneyInterpretationResponse:
    settings = get_settings()
    try:
        return await interpret_journey_request(
            payload,
            provider=provider,
            max_input_length=settings.ai_max_input_length,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post(
    "/plan-journey",
    response_model=AIPlanJourneyResponse,
    dependencies=[Depends(enforce_ai_rate_limit)],
    summary="Interpret natural-language trip request, plan deterministically, and explain",
)
async def plan_journey_with_ai_endpoint(
    payload: AIPlanJourneyRequest,
    response: Response,
    db: Session = Depends(get_db),
    provider: LLMProvider = Depends(get_llm_provider),
    _: AuthContext = Depends(current_auth_dependency),
) -> AIPlanJourneyResponse:
    settings = get_settings()
    try:
        result, status_code = await orchestrate_ai_journey_plan(
            payload,
            db=db,
            provider=provider,
            max_input_length=settings.ai_max_input_length,
        )
        response.status_code = status_code
        return result
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.post(
    "/classify-report",
    response_model=AIClassifyReportResponse,
    dependencies=[Depends(enforce_ai_rate_limit)],
    summary="Advisory classification of citizen transport report text",
)
async def classify_report_endpoint(
    payload: AIClassifyReportRequest,
    provider: LLMProvider = Depends(get_llm_provider),
    _: AuthContext = Depends(current_auth_dependency),
) -> AIClassifyReportResponse:
    settings = get_settings()
    try:
        return await classify_community_report(
            payload,
            provider=provider,
            max_input_length=settings.ai_max_input_length,
        )
    except AIProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
