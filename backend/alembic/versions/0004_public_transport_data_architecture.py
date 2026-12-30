"""Add public transport data architecture tables

Revision ID: 0004_public_transport_arch
Revises: 0003_community_reporting_system
Create Date: 2026-12-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0004_public_transport_arch"
down_revision: Union[str, Sequence[str], None] = "0003_community_reporting_system"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

STATUS_CHECK = "('verified', 'unverified', 'estimated', 'outdated', 'unavailable')"


def upgrade() -> None:
    op.create_table(
        "transport_data_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_name", sa.String(length=160), nullable=False),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("source_type", sa.String(length=64), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verification_status", sa.String(length=32), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            f"verification_status IN {STATUS_CHECK}",
            name="ck_transport_data_sources_status",
        ),
    )
    op.create_index(
        "ix_transport_data_sources_source_name",
        "transport_data_sources",
        ["source_name"],
    )
    op.create_index(
        "ix_transport_data_sources_verification_status",
        "transport_data_sources",
        ["verification_status"],
    )

    op.create_table(
        "transport_agencies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False, unique=True),
        sa.Column("agency_type", sa.String(length=64), nullable=False),
        sa.Column("contact_information", sa.String(length=255), nullable=True),
        sa.Column("website", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_transport_agencies_name",
        "transport_agencies",
        ["name"],
    )

    op.create_table(
        "transit_stops",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("external_id", sa.String(length=100), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("locality", sa.String(length=120), nullable=True),
        sa.Column("landmark", sa.String(length=160), nullable=True),
        sa.Column(
            "wheelchair_boarding_status", sa.String(length=24), nullable=False
        ),
        sa.Column("data_status", sa.String(length=32), nullable=False),
        sa.Column(
            "source_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "latitude IS NULL OR (latitude >= -90.0 AND latitude <= 90.0)",
            name="ck_transit_stops_lat_range",
        ),
        sa.CheckConstraint(
            "longitude IS NULL OR (longitude >= -180.0 AND longitude <= 180.0)",
            name="ck_transit_stops_lon_range",
        ),
        sa.CheckConstraint(
            "(latitude IS NULL) = (longitude IS NULL)",
            name="ck_transit_stops_coord_pair",
        ),
        sa.CheckConstraint(
            "wheelchair_boarding_status IN ('accessible', 'inaccessible', 'unknown')",
            name="ck_transit_stops_wheelchair_status",
        ),
        sa.CheckConstraint(
            f"data_status IN {STATUS_CHECK}",
            name="ck_transit_stops_data_status",
        ),
    )
    op.create_index("ix_transit_stops_external_id", "transit_stops", ["external_id"])
    op.create_index("ix_transit_stops_name", "transit_stops", ["name"])
    op.create_index("ix_transit_stops_data_status", "transit_stops", ["data_status"])
    op.create_index("ix_transit_stops_source_id", "transit_stops", ["source_id"])

    op.create_table(
        "transit_routes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("external_id", sa.String(length=100), nullable=True),
        sa.Column(
            "agency_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transport_agencies.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("route_number", sa.String(length=64), nullable=True),
        sa.Column("route_name", sa.String(length=200), nullable=False),
        sa.Column("transport_mode", sa.String(length=40), nullable=False),
        sa.Column("direction", sa.String(length=64), nullable=True),
        sa.Column(
            "origin_stop_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transit_stops.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "destination_stop_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transit_stops.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("data_status", sa.String(length=32), nullable=False),
        sa.Column(
            "source_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "agency_id",
            "external_id",
            name="uq_transit_routes_agency_external_id",
        ),
        sa.CheckConstraint(
            f"data_status IN {STATUS_CHECK}",
            name="ck_transit_routes_data_status",
        ),
    )
    op.create_index("ix_transit_routes_external_id", "transit_routes", ["external_id"])
    op.create_index("ix_transit_routes_agency_id", "transit_routes", ["agency_id"])
    op.create_index("ix_transit_routes_route_number", "transit_routes", ["route_number"])
    op.create_index(
        "ix_transit_routes_transport_mode", "transit_routes", ["transport_mode"]
    )
    op.create_index("ix_transit_routes_data_status", "transit_routes", ["data_status"])
    op.create_index("ix_transit_routes_source_id", "transit_routes", ["source_id"])

    op.create_table(
        "transit_route_stops",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "route_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transit_routes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "stop_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transit_stops.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("stop_sequence", sa.Integer(), nullable=False),
        sa.Column(
            "estimated_distance_from_previous", sa.Float(), nullable=True
        ),
        sa.UniqueConstraint(
            "route_id",
            "stop_sequence",
            name="uq_transit_route_stops_route_seq",
        ),
        sa.CheckConstraint(
            "stop_sequence >= 1",
            name="ck_transit_route_stops_sequence_positive",
        ),
        sa.CheckConstraint(
            "estimated_distance_from_previous IS NULL OR estimated_distance_from_previous >= 0",
            name="ck_transit_route_stops_distance_non_negative",
        ),
    )
    op.create_index(
        "ix_transit_route_stops_route_id", "transit_route_stops", ["route_id"]
    )
    op.create_index(
        "ix_transit_route_stops_stop_id", "transit_route_stops", ["stop_id"]
    )

    op.create_table(
        "transit_schedules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "route_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transit_routes.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("direction", sa.String(length=64), nullable=True),
        sa.Column("first_departure", sa.Time(), nullable=True),
        sa.Column("last_departure", sa.Time(), nullable=True),
        sa.Column("frequency_minutes", sa.Integer(), nullable=True),
        sa.Column("operating_days", sa.String(length=64), nullable=True),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_until", sa.Date(), nullable=True),
        sa.Column("data_status", sa.String(length=32), nullable=False),
        sa.Column(
            "source_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "frequency_minutes IS NULL OR frequency_minutes > 0",
            name="ck_transit_schedules_frequency_positive",
        ),
        sa.CheckConstraint(
            f"data_status IN {STATUS_CHECK}",
            name="ck_transit_schedules_data_status",
        ),
    )
    op.create_index(
        "ix_transit_schedules_route_id", "transit_schedules", ["route_id"]
    )
    op.create_index(
        "ix_transit_schedules_data_status", "transit_schedules", ["data_status"]
    )
    op.create_index(
        "ix_transit_schedules_source_id", "transit_schedules", ["source_id"]
    )

    op.create_table(
        "transit_fares",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "agency_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transport_agencies.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "route_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transit_routes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("fare_type", sa.String(length=40), nullable=False),
        sa.Column("minimum_distance", sa.Float(), nullable=True),
        sa.Column("maximum_distance", sa.Float(), nullable=True),
        sa.Column("adult_fare", sa.Numeric(10, 2), nullable=True),
        sa.Column("child_fare", sa.Numeric(10, 2), nullable=True),
        sa.Column("concession_type", sa.String(length=64), nullable=True),
        sa.Column("effective_from", sa.Date(), nullable=True),
        sa.Column("effective_until", sa.Date(), nullable=True),
        sa.Column("data_status", sa.String(length=32), nullable=False),
        sa.Column(
            "source_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("transport_data_sources.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "minimum_distance IS NULL OR minimum_distance >= 0",
            name="ck_transit_fares_min_dist_non_negative",
        ),
        sa.CheckConstraint(
            "maximum_distance IS NULL OR maximum_distance >= 0",
            name="ck_transit_fares_max_dist_non_negative",
        ),
        sa.CheckConstraint(
            "adult_fare IS NULL OR adult_fare >= 0",
            name="ck_transit_fares_adult_fare_non_negative",
        ),
        sa.CheckConstraint(
            "child_fare IS NULL OR child_fare >= 0",
            name="ck_transit_fares_child_fare_non_negative",
        ),
        sa.CheckConstraint(
            f"data_status IN {STATUS_CHECK}",
            name="ck_transit_fares_data_status",
        ),
    )
    op.create_index("ix_transit_fares_agency_id", "transit_fares", ["agency_id"])
    op.create_index("ix_transit_fares_route_id", "transit_fares", ["route_id"])
    op.create_index("ix_transit_fares_data_status", "transit_fares", ["data_status"])
    op.create_index("ix_transit_fares_source_id", "transit_fares", ["source_id"])


def downgrade() -> None:
    op.drop_table("transit_fares")
    op.drop_table("transit_schedules")
    op.drop_table("transit_route_stops")
    op.drop_table("transit_routes")
    op.drop_table("transit_stops")
    op.drop_table("transport_agencies")
    op.drop_table("transport_data_sources")
