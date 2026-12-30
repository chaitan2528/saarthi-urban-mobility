from datetime import date, datetime, time
from decimal import Decimal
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


AILanguageCode = Literal["en", "hi", "mr"]
AIDetectedLanguageCode = Literal["en", "hi", "mr", "unknown"]
AIPreferredLanguageInput = Literal["auto", "en", "hi", "mr"]
AIOptimizationType = Literal[
    "balanced",
    "fastest",
    "cheapest",
    "most_accessible",
    "fewest_transfers",
]
AICategorySuggestion = Literal[
    "damaged_roads",
    "broken_footpaths",
    "missing_wheelchair_ramps",
    "blocked_pedestrian_pathways",
    "inaccessible_bus_stops",
    "missing_tactile_paving",
    "unsafe_pedestrian_crossings",
    "other",
    "unknown",
    "review_required",
]


class AIStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    module: str
    status: str
    provider: str
    model: str
    supported_languages: list[AILanguageCode]
    rate_limit_per_minute: int
    max_input_length: int
    message: str


class AIJourneyInterpretRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=2, max_length=1000)
    preferred_language: AIPreferredLanguageInput = "auto"

    @field_validator("query")
    @classmethod
    def clean_query(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Query must contain at least 2 characters.")
        return cleaned


class AIJourneyInterpretationResponse(BaseModel):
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
    needs_clarification: bool = False
    clarification_question: str | None = None


class AIPlanJourneyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(..., min_length=2, max_length=1000)
    preferred_language: AIPreferredLanguageInput = "auto"
    include_explanation: bool = True

    @field_validator("query")
    @classmethod
    def clean_plan_query(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Query must contain at least 2 characters.")
        return cleaned


class AIJourneyExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: AILanguageCode = "en"
    summary: str
    highlights: list[str] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
    explanation_source: Literal["gemini", "deterministic_fallback"] = "gemini"


class AIPlanJourneyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "needs_clarification", "routing_error"]
    interpretation: AIJourneyInterpretationResponse
    journey_plan: JourneyPlanResponse | None = None
    explanation: AIJourneyExplanation | None = None
    message: str


class AIClassifyReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(..., min_length=4, max_length=160)
    description: str = Field(..., min_length=10, max_length=2000)
    location_description: str | None = Field(default=None, max_length=160)
    preferred_language: AILanguageCode = "en"

    @field_validator("title", "description")
    @classmethod
    def clean_report_fields(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class AIClassifyReportResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    suggested_category: AICategorySuggestion
    summary: str = Field(..., max_length=300)
    accessibility_relevant: bool
    affected_user_groups: list[str] = Field(default_factory=list)
    suggested_priority: Literal["low", "medium", "high"]
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    explanation: str
    advisory_only: bool = True
    requires_human_review: bool = True


TransitDataStatusType = Literal[
    "verified",
    "unverified",
    "estimated",
    "outdated",
    "unavailable",
]
WheelchairBoardingType = Literal["accessible", "inaccessible", "unknown"]


class TransportDataSourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_name: str = Field(..., min_length=2, max_length=160)
    source_url: str | None = Field(default=None, max_length=500)
    source_type: str = Field(..., min_length=2, max_length=64)
    published_at: datetime | None = None
    verification_status: TransitDataStatusType = "unverified"
    notes: str | None = None


class TransportAgencyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=160)
    agency_type: str = Field(..., min_length=2, max_length=64)
    contact_information: str | None = Field(default=None, max_length=255)
    website: str | None = Field(default=None, max_length=255)


class TransitStopCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: str | None = Field(default=None, max_length=100)
    name: str = Field(..., min_length=2, max_length=160)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    locality: str | None = Field(default=None, max_length=120)
    landmark: str | None = Field(default=None, max_length=160)
    wheelchair_boarding_status: WheelchairBoardingType = "unknown"
    data_status: TransitDataStatusType = "unverified"
    source_id: UUID
    last_verified_at: datetime | None = None

    @model_validator(mode="after")
    def validate_coord_pair(self) -> "TransitStopCreate":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Provide both 'latitude' and 'longitude' together.")
        return self


class TransitRouteCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: str | None = Field(default=None, max_length=100)
    agency_id: UUID
    route_number: str | None = Field(default=None, max_length=64)
    route_name: str = Field(..., min_length=2, max_length=200)
    transport_mode: str = Field(..., min_length=2, max_length=40)
    direction: str | None = Field(default=None, max_length=64)
    origin_stop_id: UUID | None = None
    destination_stop_id: UUID | None = None
    data_status: TransitDataStatusType = "unverified"
    source_id: UUID
    last_verified_at: datetime | None = None


class TransitRouteStopCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route_id: UUID
    stop_id: UUID
    stop_sequence: int = Field(..., ge=1)
    estimated_distance_from_previous: float | None = Field(default=None, ge=0.0)


class TransitScheduleCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route_id: UUID
    direction: str | None = Field(default=None, max_length=64)
    first_departure: time | None = None
    last_departure: time | None = None
    frequency_minutes: int | None = Field(default=None, gt=0)
    operating_days: str | None = Field(default=None, max_length=64)
    effective_from: date | None = None
    effective_until: date | None = None
    data_status: TransitDataStatusType = "unavailable"
    source_id: UUID
    last_verified_at: datetime | None = None


class TransitFareCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agency_id: UUID
    route_id: UUID | None = None
    fare_type: str = Field(..., min_length=2, max_length=40)
    minimum_distance: float | None = Field(default=None, ge=0.0)
    maximum_distance: float | None = Field(default=None, ge=0.0)
    adult_fare: Decimal | None = Field(default=None, ge=Decimal("0"))
    child_fare: Decimal | None = Field(default=None, ge=Decimal("0"))
    concession_type: str | None = Field(default=None, max_length=64)
    effective_from: date | None = None
    effective_until: date | None = None
    data_status: TransitDataStatusType = "unavailable"
    source_id: UUID
    last_verified_at: datetime | None = None
