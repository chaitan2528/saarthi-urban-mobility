"""Associate community reports with authenticated owners.

Revision ID: 0006_report_owner
Revises: 0005_authentication_foundation
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0006_report_owner"
down_revision: Union[str, Sequence[str], None] = "0005_authentication_foundation"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "community_reports",
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_community_reports_user_id", "community_reports", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_community_reports_user_id", table_name="community_reports")
    op.drop_column("community_reports", "user_id")
