from datetime import datetime
from typing import Any, Literal
from uuid import UUID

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
    assessment_result: str | None = None
    wheelchair_accessible: bool | None
    step_free_access: bool | None
    has_seating: bool | None
    tactile_paving: bool | None = None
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


AccessibilityStatusType = Literal["verified", "unverified", "unknown"]
AssessmentResultType = Literal[
    "suitable_based_on_verified_data",
    "unsuitable_based_on_verified_data",
    "insufficient_information",
]


class AccessibilityLocationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    id: UUID
    location_name: str
    wheelchair_accessible: bool | None
    step_free_access: bool | None
    has_seating: bool | None
    tactile_paving: bool | None
    data_status: str
    source_name: str | None = None
    last_verified_at: datetime | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class AccessibilityLocationsListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    limit: int
    offset: int
    items: list[AccessibilityLocationResponse]


class AccessibilityLocationUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    location_name: str | None = Field(default=None, min_length=2, max_length=160)
    wheelchair_accessible: bool | None = None
    step_free_access: bool | None = None
    has_seating: bool | None = None
    tactile_paving: bool | None = None
    data_status: AccessibilityStatusType
    source_name: str | None = Field(default=None, max_length=160)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("location_name")
    @classmethod
    def clean_location_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("location_name must contain at least 2 characters.")
        return cleaned


class AccessibilityAssessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    location_id: UUID | None = None
    location_name: str | None = Field(default=None, min_length=2, max_length=160)
    wheelchair_required: bool = False
    avoid_stairs: bool = False
    minimize_walking: bool = False
    require_seating: bool = False
    tactile_paving_required: bool = False
    walking_distance_m: float | None = Field(default=None, ge=0.0, le=50000.0)


class AccessibilityCriteriaItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    criterion: str
    required: bool
    status: Literal["accessible", "inaccessible", "unknown"]
    verified: bool


class AccessibilityAssessResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    result: AssessmentResultType
    verification_status: AccessibilityStatusType
    location: AccessibilityLocationResponse | None = None
    criteria: list[AccessibilityCriteriaItem]
    warnings: list[str]
    message: str


ReportCategorySlug = Literal[
    "damaged_roads",
    "broken_footpaths",
    "missing_wheelchair_ramps",
    "blocked_pedestrian_pathways",
    "inaccessible_bus_stops",
    "missing_tactile_paving",
    "unsafe_pedestrian_crossings",
    "other",
]

ReportStatusSlug = Literal[
    "submitted",
    "under_review",
    "verified",
    "in_progress",
    "resolved",
    "rejected",
]


class ReportSubmissionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: ReportCategorySlug
    title: str = Field(..., min_length=4, max_length=160)
    description: str = Field(..., min_length=10, max_length=2000)
    location_name: str | None = Field(default=None, max_length=160)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    reporter_name: str | None = Field(default=None, max_length=120)
    reporter_contact: str | None = Field(default=None, max_length=160)

    @field_validator("title", "description")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def check_location_and_coords(self) -> "ReportSubmissionInput":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Provide both 'latitude' and 'longitude' together.")
        if not self.location_name and self.latitude is None:
            raise ValueError(
                "Provide either 'location_name' or both 'latitude' and 'longitude'."
            )
        return self


class ReportImagePublicInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    content_type: str
    file_size_bytes: int
    created_at: datetime


class ReportImageAdminInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    storage_key: str
    storage_backend: str
    content_type: str
    file_size_bytes: int
    created_at: datetime


class ReportStatusHistoryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    previous_status: str | None
    new_status: str
    updated_by: str
    note: str | None = None
    changed_at: datetime


class PublicReportResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    category: str
    category_name: str
    title: str
    description: str
    location_name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    reporter_name: str | None = None
    status: str
    status_name: str
    data_status: str
    has_image: bool
    images: list[ReportImagePublicInfo]
    created_at: datetime
    updated_at: datetime


class PublicReportsListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    limit: int
    offset: int
    items: list[PublicReportResponse]


class AdminReportResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    category: str
    category_name: str
    title: str
    description: str
    location_name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    reporter_name: str | None = None
    reporter_contact: str | None = None
    status: str
    status_name: str
    data_status: str
    images: list[ReportImageAdminInfo]
    status_history: list[ReportStatusHistoryItem]
    created_at: datetime
    updated_at: datetime


class AdminReportsListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    limit: int
    offset: int
    items: list[AdminReportResponse]


class ReportStatusUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ReportStatusSlug
    updated_by: str = Field(default="admin", min_length=2, max_length=120)
    note: str | None = Field(default=None, max_length=1000)
