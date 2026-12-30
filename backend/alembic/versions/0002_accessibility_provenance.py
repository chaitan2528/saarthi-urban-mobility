"""Add source_name and last_verified_at to accessibility_info

Revision ID: 0002_accessibility_provenance
Revises: 0001_initial_tables
Create Date: 2026-12-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_accessibility_provenance"
down_revision: Union[str, Sequence[str], None] = "0001_initial_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "accessibility_info",
        sa.Column("source_name", sa.String(length=160), nullable=True),
    )
    op.add_column(
        "accessibility_info",
        sa.Column(
            "last_verified_at", sa.DateTime(timezone=True), nullable=True
        ),
    )


def downgrade() -> None:
    op.drop_column("accessibility_info", "last_verified_at")
    op.drop_column("accessibility_info", "source_name")
