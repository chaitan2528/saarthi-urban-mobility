from fastapi import APIRouter
from app.schemas import ModuleStatusResponse

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])


@router.get("/status", response_model=ModuleStatusResponse)
def reports_status() -> ModuleStatusResponse:
    return ModuleStatusResponse(
        module="reports",
        status="pending_implementation",
        message="Community report submission endpoints will be added in the next stage.",
    )
