"""Extend community_reports and add report_status_history and report_images

Revision ID: 0003_community_reporting_system
Revises: 0002_accessibility_provenance
Create Date: 2026-12-30
"""

from typing import Sequence, Union
import uuid
from datetime import datetime, timezone

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_community_reporting_system"
down_revision: Union[str, Sequence[str], None] = "0002_accessibility_provenance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_CATEGORIES = [
    ("damaged_roads", "Damaged Roads", "Potholes, broken pavement, or road damage."),
    ("broken_footpaths", "Broken Footpaths", "Cracked, uneven, or collapsed sidewalks."),
    ("missing_wheelchair_ramps", "Missing Wheelchair Ramps", "Curb or entrance lacking step-free ramp."),
    ("blocked_pedestrian_pathways", "Blocked Pedestrian Pathways", "Obstructions blocking pedestrian movement."),
    ("inaccessible_bus_stops", "Inaccessible Bus Stops", "Bus stop missing shelter, seating, or safe boarding."),
    ("missing_tactile_paving", "Missing Tactile Paving", "Absent or damaged tactile guidance tiles."),
    ("unsafe_pedestrian_crossings", "Unsafe Pedestrian Crossings", "Missing zebra crossing, signal, or lighting."),
    ("other", "Other", "Other public urban mobility issue."),
]

DEFAULT_STATUSES = [
    ("submitted", "Submitted"),
    ("under_review", "Under Review"),
    ("verified", "Verified"),
    ("in_progress", "In Progress"),
    ("resolved", "Resolved"),
    ("rejected", "Rejected"),
]


def upgrade() -> None:
    op.add_column(
        "community_reports",
        sa.Column("latitude", sa.Float(), nullable=True),
    )
    op.add_column(
        "community_reports",
        sa.Column("longitude", sa.Float(), nullable=True),
    )
    op.add_column(
        "community_reports",
        sa.Column("reporter_name", sa.String(length=120), nullable=True),
    )
    op.add_column(
        "community_reports",
        sa.Column("reporter_contact", sa.String(length=160), nullable=True),
    )

    op.create_index(
        "ix_community_reports_category_id",
        "community_reports",
        ["category_id"],
    )
    op.create_index(
        "ix_community_reports_status_id",
        "community_reports",
        ["status_id"],
    )
    op.create_index(
        "ix_community_reports_created_at",
        "community_reports",
        ["created_at"],
    )

    op.create_table(
        "report_status_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "report_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("community_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "previous_status_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("report_statuses.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "new_status_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("report_statuses.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("updated_by", sa.String(length=120), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column(
            "changed_at", sa.DateTime(timezone=True), nullable=False
        ),
    )
    op.create_index(
        "ix_report_status_history_report_id",
        "report_status_history",
        ["report_id"],
    )
    op.create_index(
        "ix_report_status_history_changed_at",
        "report_status_history",
        ["changed_at"],
    )

    op.create_table(
        "report_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "report_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("community_reports.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "storage_key", sa.String(length=255), nullable=False, unique=True
        ),
        sa.Column("storage_backend", sa.String(length=32), nullable=False),
        sa.Column("content_type", sa.String(length=64), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False
        ),
    )
    op.create_index(
        "ix_report_images_report_id",
        "report_images",
        ["report_id"],
    )

    # Idempotently ensure canonical lookup categories and statuses exist
    now = datetime.now(timezone.utc)
    conn = op.get_bind()
    for slug, name, desc in DEFAULT_CATEGORIES:
        conn.execute(
            sa.text(
                "INSERT INTO report_categories (id, slug, name, description, created_at) "
                "VALUES (:id, :slug, :name, :desc, :created_at) "
                "ON CONFLICT (slug) DO NOTHING"
            ),
            {
                "id": uuid.uuid4(),
                "slug": slug,
                "name": name,
                "desc": desc,
                "created_at": now,
            },
        )
    for slug, name in DEFAULT_STATUSES:
        conn.execute(
            sa.text(
                "INSERT INTO report_statuses (id, slug, name, created_at) "
                "VALUES (:id, :slug, :name, :created_at) "
                "ON CONFLICT (slug) DO NOTHING"
            ),
            {
                "id": uuid.uuid4(),
                "slug": slug,
                "name": name,
                "created_at": now,
            },
        )


def downgrade() -> None:
    op.drop_index("ix_report_images_report_id", table_name="report_images")
    op.drop_table("report_images")

    op.drop_index(
        "ix_report_status_history_changed_at",
        table_name="report_status_history",
    )
    op.drop_index(
        "ix_report_status_history_report_id",
        table_name="report_status_history",
    )
    op.drop_table("report_status_history")

    op.drop_index("ix_community_reports_created_at", table_name="community_reports")
    op.drop_index("ix_community_reports_status_id", table_name="community_reports")
    op.drop_index("ix_community_reports_category_id", table_name="community_reports")

    op.drop_column("community_reports", "reporter_contact")
    op.drop_column("community_reports", "reporter_name")
    op.drop_column("community_reports", "longitude")
    op.drop_column("community_reports", "latitude")
