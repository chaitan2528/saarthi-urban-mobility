from datetime import datetime, timezone

from fastapi import FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app.database import check_database_connection, get_settings
from app.routers import accessibility, admin_transport, admin_users, ai, auth, dashboard, journeys, locations, reports, transport
from app.schemas import HealthResponse, WelcomeResponse

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=(
        "Backend API foundation for SAARTHI — Smart AI-Assisted Route, "
        "Transit & Human-centric Intelligence (Chhatrapati Sambhajinagar)."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token"],
)

app.include_router(journeys.router)
app.include_router(reports.router)
app.include_router(accessibility.router)
app.include_router(dashboard.router)
app.include_router(ai.router)
app.include_router(admin_transport.router)
app.include_router(transport.router)
app.include_router(locations.router)
app.include_router(auth.router)
app.include_router(admin_users.router)


@app.get("/", response_model=WelcomeResponse, tags=["General"])
def read_root() -> WelcomeResponse:
    """Return basic API welcome metadata."""
    return WelcomeResponse(
        service=settings.app_name,
        message="Welcome to the SAARTHI Urban Mobility API.",
        city="Chhatrapati Sambhajinagar, Maharashtra, India",
        docs_url="/docs",
    )


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["General"],
    summary="Verify API and PostgreSQL database connectivity",
)
def health_check(response: Response) -> HealthResponse:
    """Check whether FastAPI and PostgreSQL 17 are reachable."""
    db_ok, db_error = check_database_connection()
    now = datetime.now(timezone.utc)

    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(
            status="degraded",
            database="unavailable",
            detail=f"Database connection failed ({db_error}).",
            timestamp=now,
        )

    return HealthResponse(
        status="ok",
        database="connected",
        detail=None,
        timestamp=now,
    )
