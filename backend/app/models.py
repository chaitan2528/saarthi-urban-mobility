import uuid
from datetime import date, datetime, time, timezone
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    JSON,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    """Registered account with a server-side session identity."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "account_status IN ('active', 'suspended', 'pending')",
            name="ck_users_account_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    account_status: Mapped[str] = mapped_column(String(24), nullable=False, default="active", index=True)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    roles: Mapped[list["UserRole"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    sessions: Mapped[list["AuthSession"]] = relationship(back_populates="user", cascade="all, delete-orphan")

    @property
    def email_verified(self) -> bool:
        return self.email_verified_at is not None


class Role(Base):
    """Named authorization role; privileged assignment is handled in Stage 3."""

    __tablename__ = "roles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user_roles: Mapped[list["UserRole"]] = relationship(back_populates="role")
    role_permissions: Mapped[list["RolePermission"]] = relationship(back_populates="role", cascade="all, delete-orphan")


class Permission(Base):
    """Named permission catalog for future backend RBAC guards."""

    __tablename__ = "permissions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    role_permissions: Mapped[list["RolePermission"]] = relationship(back_populates="permission", cascade="all, delete-orphan")


class UserRole(Base):
    """User-to-role assignment with an auditable assignment timestamp."""

    __tablename__ = "user_roles"
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_roles_user_role"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="roles")
    role: Mapped["Role"] = relationship(back_populates="user_roles")


class RolePermission(Base):
    """Role-to-permission assignment catalog."""

    __tablename__ = "role_permissions"
    __table_args__ = (UniqueConstraint("role_id", "permission_id", name="uq_role_permissions_role_permission"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False, index=True)
    permission_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("permissions.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    role: Mapped["Role"] = relationship(back_populates="role_permissions")
    permission: Mapped["Permission"] = relationship(back_populates="role_permissions")


class AuthSession(Base):
    """Opaque server-managed session; the raw token is never persisted."""

    __tablename__ = "auth_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    csrf_token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)

    user: Mapped["User"] = relationship(back_populates="sessions")


class EmailVerificationToken(Base):
    """Single-use, expiring token for registration email verification."""

    __tablename__ = "email_verification_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class PasswordResetToken(Base):
    """Single-use, expiring token for password reset flow."""

    __tablename__ = "password_reset_tokens"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class AdminAuditLog(Base):
    """Immutable record of privileged backend actions."""

    __tablename__ = "admin_audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    actor_label: Mapped[str] = mapped_column(String(320), nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(80), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(80), nullable=True, index=True)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)


class ReportCategory(Base):
    """Lookup table for community transport report categories."""

    __tablename__ = "report_categories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    reports: Mapped[list["CommunityReport"]] = relationship(
        back_populates="category"
    )


class ReportStatus(Base):
    """Moderation workflow status for community reports."""

    __tablename__ = "report_statuses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    reports: Mapped[list["CommunityReport"]] = relationship(
        back_populates="status"
    )


class AccessibilityInfo(Base):
    """Tri-state accessibility metadata (None means unverified/unavailable)."""

    __tablename__ = "accessibility_info"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    location_name: Mapped[str] = mapped_column(String(160), nullable=False)
    wheelchair_accessible: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    step_free_access: Mapped[bool | None] = mapped_column(
        Boolean, nullable=True
    )
    has_seating: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    tactile_paving: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    data_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unavailable"
    )
    source_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    reports: Mapped[list["CommunityReport"]] = relationship(
        back_populates="accessibility_info"
    )


class CommunityReport(Base):
    """Commuter-submitted transport or accessibility reports."""

    __tablename__ = "community_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    location_name: Mapped[str | None] = mapped_column(
        String(160), nullable=True
    )
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    reporter_name: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    reporter_contact: Mapped[str | None] = mapped_column(
        String(160), nullable=True
    )

    category_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("report_categories.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("report_statuses.id", ondelete="RESTRICT"),
        nullable=False,
    )
    accessibility_info_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("accessibility_info.id", ondelete="SET NULL"),
        nullable=True,
    )

    data_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="community_reported"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    category: Mapped["ReportCategory"] = relationship(back_populates="reports")
    status: Mapped["ReportStatus"] = relationship(back_populates="reports")
    accessibility_info: Mapped["AccessibilityInfo | None"] = relationship(
        back_populates="reports"
    )
    owner: Mapped["User | None"] = relationship()
    status_history: Mapped[list["ReportStatusHistory"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ReportStatusHistory.changed_at.asc()",
    )
    images: Mapped[list["ReportImage"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
    )


class ReportStatusHistory(Base):
    """Immutable audit trail of report lifecycle status transitions."""

    __tablename__ = "report_status_history"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("community_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_status_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("report_statuses.id", ondelete="RESTRICT"),
        nullable=True,
    )
    new_status_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("report_statuses.id", ondelete="RESTRICT"),
        nullable=False,
    )
    updated_by: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    report: Mapped["CommunityReport"] = relationship(
        back_populates="status_history"
    )
    previous_status: Mapped["ReportStatus | None"] = relationship(
        foreign_keys=[previous_status_id]
    )
    new_status: Mapped["ReportStatus"] = relationship(
        foreign_keys=[new_status_id]
    )


class ReportImage(Base):
    """Metadata and safe server-generated storage reference for report images."""

    __tablename__ = "report_images"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("community_reports.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    storage_key: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    storage_backend: Mapped[str] = mapped_column(
        String(32), nullable=False, default="local"
    )
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    report: Mapped["CommunityReport"] = relationship(back_populates="images")


TRANSIT_DATA_STATUS_VALUES = (
    "verified",
    "unverified",
    "estimated",
    "outdated",
    "unavailable",
)
TRANSIT_STATUS_CHECK = (
    "('verified', 'unverified', 'estimated', 'outdated', 'unavailable')"
)


class TransportDataSource(Base):
    """Provenance registry for every imported or audited public transport dataset."""

    __tablename__ = "transport_data_sources"
    __table_args__ = (
        CheckConstraint(
            f"verification_status IN {TRANSIT_STATUS_CHECK}",
            name="ck_transport_data_sources_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    source_name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified", index=True
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    stops: Mapped[list["TransitStop"]] = relationship(back_populates="source")
    routes: Mapped[list["TransitRoute"]] = relationship(back_populates="source")
    schedules: Mapped[list["TransitSchedule"]] = relationship(back_populates="source")
    fares: Mapped[list["TransitFare"]] = relationship(back_populates="source")


class TransportAgency(Base):
    """Public or regional transit operator/authority."""

    __tablename__ = "transport_agencies"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(
        String(160), unique=True, nullable=False, index=True
    )
    agency_type: Mapped[str] = mapped_column(String(64), nullable=False)
    contact_information: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    website: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    routes: Mapped[list["TransitRoute"]] = relationship(back_populates="agency")
    fares: Mapped[list["TransitFare"]] = relationship(back_populates="agency")


class TransitStop(Base):
    """Physical stop or station node; missing coordinates remain NULL."""

    __tablename__ = "transit_stops"
    __table_args__ = (
        CheckConstraint(
            "latitude IS NULL OR (latitude >= -90.0 AND latitude <= 90.0)",
            name="ck_transit_stops_lat_range",
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -180.0 AND longitude <= 180.0)",
            name="ck_transit_stops_lon_range",
        ),
        CheckConstraint(
            "(latitude IS NULL) = (longitude IS NULL)",
            name="ck_transit_stops_coord_pair",
        ),
        CheckConstraint(
            "wheelchair_boarding_status IN ('accessible', 'inaccessible', 'unknown')",
            name="ck_transit_stops_wheelchair_status",
        ),
        CheckConstraint(
            f"data_status IN {TRANSIT_STATUS_CHECK}",
            name="ck_transit_stops_data_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    external_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    locality: Mapped[str | None] = mapped_column(String(120), nullable=True)
    landmark: Mapped[str | None] = mapped_column(String(160), nullable=True)
    wheelchair_boarding_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="unknown"
    )
    data_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified", index=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    source: Mapped["TransportDataSource"] = relationship(back_populates="stops")
    route_stops: Mapped[list["TransitRouteStop"]] = relationship(
        back_populates="stop"
    )


class TransitRoute(Base):
    """Named public transport route operated by an agency."""

    __tablename__ = "transit_routes"
    __table_args__ = (
        UniqueConstraint(
            "agency_id",
            "external_id",
            name="uq_transit_routes_agency_external_id",
        ),
        CheckConstraint(
            f"data_status IN {TRANSIT_STATUS_CHECK}",
            name="ck_transit_routes_data_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    external_id: Mapped[str | None] = mapped_column(
        String(100), nullable=True, index=True
    )
    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transport_agencies.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    route_number: Mapped[str | None] = mapped_column(
        String(64), nullable=True, index=True
    )
    route_name: Mapped[str] = mapped_column(String(200), nullable=False)
    transport_mode: Mapped[str] = mapped_column(
        String(40), nullable=False, index=True
    )
    direction: Mapped[str | None] = mapped_column(String(64), nullable=True)
    origin_stop_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transit_stops.id", ondelete="SET NULL"),
        nullable=True,
    )
    destination_stop_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transit_stops.id", ondelete="SET NULL"),
        nullable=True,
    )
    data_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unverified", index=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    agency: Mapped["TransportAgency"] = relationship(back_populates="routes")
    source: Mapped["TransportDataSource"] = relationship(back_populates="routes")
    origin_stop: Mapped["TransitStop | None"] = relationship(
        foreign_keys=[origin_stop_id]
    )
    destination_stop: Mapped["TransitStop | None"] = relationship(
        foreign_keys=[destination_stop_id]
    )
    route_stops: Mapped[list["TransitRouteStop"]] = relationship(
        back_populates="route",
        cascade="all, delete-orphan",
        order_by="TransitRouteStop.stop_sequence.asc()",
    )
    schedules: Mapped[list["TransitSchedule"]] = relationship(
        back_populates="route",
        cascade="all, delete-orphan",
    )
    fares: Mapped[list["TransitFare"]] = relationship(back_populates="route")


class TransitRouteStop(Base):
    """Ordered stop membership along a TransitRoute; prevents duplicate sequences."""

    __tablename__ = "transit_route_stops"
    __table_args__ = (
        UniqueConstraint(
            "route_id",
            "stop_sequence",
            name="uq_transit_route_stops_route_seq",
        ),
        CheckConstraint(
            "stop_sequence >= 1",
            name="ck_transit_route_stops_sequence_positive",
        ),
        CheckConstraint(
            "estimated_distance_from_previous IS NULL OR estimated_distance_from_previous >= 0",
            name="ck_transit_route_stops_distance_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transit_routes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    stop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transit_stops.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    stop_sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_distance_from_previous: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )

    route: Mapped["TransitRoute"] = relationship(back_populates="route_stops")
    stop: Mapped["TransitStop"] = relationship(back_populates="route_stops")


class TransitSchedule(Base):
    """Static timetable or headway metadata; missing timings remain NULL."""

    __tablename__ = "transit_schedules"
    __table_args__ = (
        CheckConstraint(
            "frequency_minutes IS NULL OR frequency_minutes > 0",
            name="ck_transit_schedules_frequency_positive",
        ),
        CheckConstraint(
            f"data_status IN {TRANSIT_STATUS_CHECK}",
            name="ck_transit_schedules_data_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    route_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transit_routes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    direction: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_departure: Mapped[time | None] = mapped_column(Time, nullable=True)
    last_departure: Mapped[time | None] = mapped_column(Time, nullable=True)
    frequency_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    operating_days: Mapped[str | None] = mapped_column(String(64), nullable=True)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unavailable", index=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    route: Mapped["TransitRoute"] = relationship(back_populates="schedules")
    source: Mapped["TransportDataSource"] = relationship(back_populates="schedules")


class TransitFare(Base):
    """Fare rules in INR; missing fare values remain NULL."""

    __tablename__ = "transit_fares"
    __table_args__ = (
        CheckConstraint(
            "minimum_distance IS NULL OR minimum_distance >= 0",
            name="ck_transit_fares_min_dist_non_negative",
        ),
        CheckConstraint(
            "maximum_distance IS NULL OR maximum_distance >= 0",
            name="ck_transit_fares_max_dist_non_negative",
        ),
        CheckConstraint(
            "adult_fare IS NULL OR adult_fare >= 0",
            name="ck_transit_fares_adult_fare_non_negative",
        ),
        CheckConstraint(
            "child_fare IS NULL OR child_fare >= 0",
            name="ck_transit_fares_child_fare_non_negative",
        ),
        CheckConstraint(
            f"data_status IN {TRANSIT_STATUS_CHECK}",
            name="ck_transit_fares_data_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    agency_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transport_agencies.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    route_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transit_routes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    fare_type: Mapped[str] = mapped_column(String(40), nullable=False)
    minimum_distance: Mapped[float | None] = mapped_column(Float, nullable=True)
    maximum_distance: Mapped[float | None] = mapped_column(Float, nullable=True)
    adult_fare: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    child_fare: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    concession_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    effective_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unavailable", index=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    agency: Mapped["TransportAgency"] = relationship(back_populates="fares")
    route: Mapped["TransitRoute | None"] = relationship(back_populates="fares")
    source: Mapped["TransportDataSource"] = relationship(back_populates="fares")
