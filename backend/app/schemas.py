from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class WelcomeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service: str
    message: str
    city: str
    docs_url: str


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    database: str
    detail: str | None = None
    timestamp: datetime


class DashboardStatsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    community_reports_count: int
    report_categories_count: int
    report_statuses_count: int
    accessibility_records_count: int
    generated_at: datetime


class ModuleStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    module: str
    status: str
    message: str


class LocationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=160)
    lat: float | None = Field(default=None, ge=-90.0, le=90.0)
    lon: float | None = Field(default=None, ge=-180.0, le=180.0)

    @field_validator("name")
    @classmethod
    def strip_non_empty_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Location name must contain at least 2 characters.")
        return cleaned

    @model_validator(mode="after")
    def validate_coordinate_pair(self) -> "LocationInput":
        if (self.lat is None) != (self.lon is None):
            raise ValueError("Provide both 'lat' and 'lon' together.")
        return self


class AccessibilityRequirements(BaseModel):
    model_config = ConfigDict(extra="forbid")

    wheelchair: bool = False
    avoid_stairs: bool = False
    minimize_walking: bool = False


TravelPreferenceType = Literal[
    "balanced",
    "fastest",
    "cheapest",
    "most_accessible",
    "accessibility",
    "fewest_transfers",
]

BudgetPreferenceType = Literal["low", "medium", "any"]


class JourneyPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    origin: str | LocationInput
    destination: str | LocationInput
    travel_preference: TravelPreferenceType = "balanced"
    budget_preference: BudgetPreferenceType = "any"
    accessibility_requirements: AccessibilityRequirements = Field(
        default_factory=AccessibilityRequirements
    )

    @field_validator("origin", "destination")
    @classmethod
    def validate_location_field(
        cls, value: str | LocationInput
    ) -> str | LocationInput:
        if isinstance(value, str):
            cleaned = value.strip()
            if len(cleaned) < 2:
                raise ValueError("Location text must be at least 2 characters.")
            return cleaned
        return value


class JourneyAccessibilityDetails(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_status: str
    wheelchair_accessible: bool | None
    step_free_access: bool | None
    has_seating: bool | None
    notes: str


class JourneyOption(BaseModel):
    model_config = ConfigDict(extra="forbid")

    journey_id: str
    label: str
    transport_modes: list[str]
    estimated_duration_min: float
    distance_km: float
    estimated_cost: dict[str, Any] | None = None
    walking_distance_m: float | None = None
    accessibility: JourneyAccessibilityDetails
    data_verification_status: str
    source: str
    geometry: dict[str, Any] | None = None


class JourneyPlanResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    success: bool
    origin: str
    destination: str
    journeys: list[JourneyOption]
    recommended_journey: JourneyOption | None = None
    data_sources: list[str]
    warnings: list[str]
    message: str


class ProviderInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    category: str
    status: str
    data_reliability: str
    description: str


class ProvidersResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    city: str
    providers: list[ProviderInfo]
