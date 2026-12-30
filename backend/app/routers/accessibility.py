from fastapi import APIRouter
from app.schemas import ModuleStatusResponse

router = APIRouter(prefix="/api/v1/accessibility", tags=["Accessibility"])


@router.get("/status", response_model=ModuleStatusResponse)
def accessibility_status() -> ModuleStatusResponse:
    return ModuleStatusResponse(
        module="accessibility",
        status="pending_implementation",
        message="Accessibility lookup endpoints will be added after verified records are seeded.",
    )
