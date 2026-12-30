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


class AuthRegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=3, max_length=320)
    password: str = Field(..., min_length=10, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or normalized.startswith("@") or normalized.endswith("@"):
            raise ValueError("Enter a valid email address.")
        return normalized


class AuthLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=3, max_length=320)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class AuthUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: UUID
    email: str
    account_status: Literal["active", "suspended", "pending"]
    email_verified: bool
    created_at: datetime


class AuthMessageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str
    user: AuthUserResponse | None = None


class RoleAssignmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "moderator", "admin", "super_admin"]


class RoleAssignmentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    email: str
    roles: list[str]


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
    # `updated_by` was accepted by the legacy API but is intentionally ignored;
    # the backend derives the actor from the authenticated session.
    model_config = ConfigDict(extra="ignore")

    status: ReportStatusSlug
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


TransitDatasetType = Literal[
    "agencies",
    "stops",
    "routes",
    "route_stops",
    "schedules",
    "fares",
]


class TransitRowIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    row_number: int
    field: str | None = None
    message: str


class TransitImportReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_name: str
    dataset_type: TransitDatasetType
    source: str | None = None
    source_id: UUID | None = None
    validation_timestamp: datetime
    total_records: int
    valid_records: int
    invalid_records: int
    warnings: list[str]
    duplicate_candidates: list[TransitRowIssue]
    errors: list[TransitRowIssue]
    import_status: Literal[
        "dry_run_passed",
        "dry_run_failed",
        "imported",
        "completed_with_skips",
        "failed_rolled_back",
    ]
    imported_records: int
    skipped_records: int
    rejected_records: int


class TransitImportsStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    auth_mode: str
    table_counts: dict[str, int]
    recent_reports: list[TransitImportReport]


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


class TransportDataSourceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    source_name: str
    source_url: str | None = None
    source_type: str
    retrieved_at: datetime
    published_at: datetime | None = None
    verification_status: TransitDataStatusType
    notes: str | None = None


class TransitDataQualityInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    data_status: TransitDataStatusType
    is_verified: bool
    is_estimated: bool
    is_outdated: bool
    is_unavailable: bool
    last_verified_at: datetime | None = None
    source: TransportDataSourceResponse


class TransportAgencyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    name: str
    agency_type: str
    contact_information: str | None = None
    website: str | None = None
    created_at: datetime


class TransportAgenciesListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    limit: int
    offset: int
    agencies: list[TransportAgencyResponse]


class TransitStopResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    external_id: str | None = None
    name: str
    latitude: float | None = None
    longitude: float | None = None
    has_coordinates: bool
    locality: str | None = None
    landmark: str | None = None
    wheelchair_boarding_status: WheelchairBoardingType
    data_quality: TransitDataQualityInfo
    created_at: datetime


class TransitStopsListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    limit: int
    offset: int
    stops: list[TransitStopResponse]


class NearbyTransitStopItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stop: TransitStopResponse
    distance_km: float


class NearbyTransitStopsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_latitude: float
    query_longitude: float
    radius_km: float
    total_matches: int
    excluded_missing_coordinates_count: int
    stops: list[NearbyTransitStopItem]


class TransitRouteSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    external_id: str | None = None
    agency_id: UUID
    agency_name: str
    route_number: str | None = None
    route_name: str
    transport_mode: str
    direction: str | None = None
    origin_stop_id: UUID | None = None
    origin_stop_name: str | None = None
    destination_stop_id: UUID | None = None
    destination_stop_name: str | None = None
    data_quality: TransitDataQualityInfo
    created_at: datetime


class TransitRoutesListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total: int
    limit: int
    offset: int
    routes: list[TransitRouteSummaryResponse]


class TransitRouteDetailResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route: TransitRouteSummaryResponse
    agency: TransportAgencyResponse
    origin_stop: TransitStopResponse | None = None
    destination_stop: TransitStopResponse | None = None
    stop_count: int
    schedule_count: int
    fare_count: int


class TransitRouteStopItemResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    route_id: UUID
    stop_sequence: int
    estimated_distance_from_previous: float | None = None
    stop: TransitStopResponse


class TransitRouteStopsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route_id: UUID
    route_number: str | None = None
    route_name: str
    total_stops: int
    stops: list[TransitRouteStopItemResponse]


class TransitScheduleResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    route_id: UUID
    direction: str | None = None
    first_departure: time | None = None
    last_departure: time | None = None
    frequency_minutes: int | None = None
    operating_days: str | None = None
    effective_from: date | None = None
    effective_until: date | None = None
    data_quality: TransitDataQualityInfo
    created_at: datetime


class TransitRouteSchedulesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route_id: UUID
    route_number: str | None = None
    route_name: str
    total_schedules: int
    schedules: list[TransitScheduleResponse]


class TransitFareResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: UUID
    agency_id: UUID
    route_id: UUID | None = None
    scope: Literal["route_specific", "agency_general"]
    fare_type: str
    minimum_distance: float | None = None
    maximum_distance: float | None = None
    adult_fare: Decimal | None = None
    child_fare: Decimal | None = None
    concession_type: str | None = None
    effective_from: date | None = None
    effective_until: date | None = None
    data_quality: TransitDataQualityInfo
    created_at: datetime


class TransitRouteFaresResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route_id: UUID
    route_number: str | None = None
    route_name: str
    agency_id: UUID
    agency_name: str
    total_fares: int
    fares: list[TransitFareResponse]


class TransitStopUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: str | None = Field(default=None, max_length=100)
    name: str | None = Field(default=None, min_length=2, max_length=160)
    latitude: float | None = Field(default=None, ge=-90.0, le=90.0)
    longitude: float | None = Field(default=None, ge=-180.0, le=180.0)
    clear_coordinates: bool = False
    locality: str | None = Field(default=None, max_length=120)
    landmark: str | None = Field(default=None, max_length=160)
    wheelchair_boarding_status: WheelchairBoardingType | None = None
    data_status: TransitDataStatusType | None = None
    source_id: UUID | None = None
    last_verified_at: datetime | None = None

    @model_validator(mode="after")
    def validate_coord_pair(self) -> "TransitStopUpdate":
        if not self.clear_coordinates and ((self.latitude is None) != (self.longitude is None)):
            raise ValueError("Provide both 'latitude' and 'longitude' together.")
        return self


class TransitRouteUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_id: str | None = Field(default=None, max_length=100)
    agency_id: UUID | None = None
    route_number: str | None = Field(default=None, max_length=64)
    route_name: str | None = Field(default=None, min_length=2, max_length=200)
    transport_mode: str | None = Field(default=None, min_length=2, max_length=40)
    direction: str | None = Field(default=None, max_length=64)
    origin_stop_id: UUID | None = None
    destination_stop_id: UUID | None = None
    data_status: TransitDataStatusType | None = None
    source_id: UUID | None = None
    last_verified_at: datetime | None = None


class TransitRouteStopAttachRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stop_id: UUID
    stop_sequence: int = Field(..., ge=1)
    estimated_distance_from_previous: float | None = Field(default=None, ge=0.0)


class TransitRouteStopUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    stop_id: UUID | None = None
    stop_sequence: int | None = Field(default=None, ge=1)
    estimated_distance_from_previous: float | None = Field(default=None, ge=0.0)


class TransitScheduleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    direction: str | None = Field(default=None, max_length=64)
    first_departure: time | None = None
    last_departure: time | None = None
    frequency_minutes: int | None = Field(default=None, gt=0)
    operating_days: str | None = Field(default=None, max_length=64)
    effective_from: date | None = None
    effective_until: date | None = None
    data_status: TransitDataStatusType | None = None
    source_id: UUID | None = None
    last_verified_at: datetime | None = None


class LocationSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    place_id: str
    display_name: str
    short_name: str
    latitude: float
    longitude: float
    category: str | None = None
    place_type: str | None = None
    source: str
    data_status: Literal["estimated"] = "estimated"


class LocationSearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str
    total_results: int
    cached: bool
    source: str
    results: list[LocationSuggestion]


class TransitFareUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    route_id: UUID | None = None
    fare_type: str | None = Field(default=None, min_length=2, max_length=40)
    minimum_distance: float | None = Field(default=None, ge=0.0)
    maximum_distance: float | None = Field(default=None, ge=0.0)
    adult_fare: Decimal | None = Field(default=None, ge=Decimal("0"))
    child_fare: Decimal | None = Field(default=None, ge=Decimal("0"))
    concession_type: str | None = Field(default=None, max_length=64)
    effective_from: date | None = None
    effective_until: date | None = None
    data_status: TransitDataStatusType | None = None
    source_id: UUID | None = None
    last_verified_at: datetime | None = None
