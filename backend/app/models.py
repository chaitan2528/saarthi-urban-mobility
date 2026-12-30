import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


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
