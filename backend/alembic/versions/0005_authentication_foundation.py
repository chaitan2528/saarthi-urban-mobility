"""Add users, roles, sessions and account recovery token storage.

Revision ID: 0005_authentication_foundation
Revises: 0004_public_transport_arch
"""

from datetime import datetime, timezone
import uuid
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0005_authentication_foundation"
down_revision: Union[str, Sequence[str], None] = "0004_public_transport_arch"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _id() -> uuid.UUID:
    return uuid.uuid4()


def upgrade() -> None:
    now = datetime.now(timezone.utc)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(length=320), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("account_status", sa.String(length=24), nullable=False, server_default="active"),
        sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "account_status IN ('active', 'suspended', 'pending')",
            name="ck_users_account_status",
        ),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_account_status", "users", ["account_status"])

    op.create_table(
        "roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=32), nullable=False, unique=True),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "permissions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=80), nullable=False, unique=True),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "user_roles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "role_id", name="uq_user_roles_user_role"),
    )
    op.create_index("ix_user_roles_user_id", "user_roles", ["user_id"])
    op.create_index("ix_user_roles_role_id", "user_roles", ["role_id"])

    op.create_table(
        "role_permissions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("role_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("roles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("permission_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("permissions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("role_id", "permission_id", name="uq_role_permissions_role_permission"),
    )
    op.create_index("ix_role_permissions_role_id", "role_permissions", ["role_id"])
    op.create_index("ix_role_permissions_permission_id", "role_permissions", ["permission_id"])

    op.create_table(
        "auth_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_token_hash", sa.String(length=64), nullable=False, unique=True),
        sa.Column("csrf_token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("user_agent", sa.String(length=512), nullable=True),
    )
    op.create_index("ix_auth_sessions_user_id", "auth_sessions", ["user_id"])
    op.create_index("ix_auth_sessions_session_token_hash", "auth_sessions", ["session_token_hash"], unique=True)
    op.create_index("ix_auth_sessions_expires_at", "auth_sessions", ["expires_at"])
    op.create_index("ix_auth_sessions_revoked_at", "auth_sessions", ["revoked_at"])

    for table_name in ("email_verification_tokens", "password_reset_tokens"):
        op.create_table(
            table_name,
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(f"ix_{table_name}_user_id", table_name, ["user_id"])
        op.create_index(f"ix_{table_name}_token_hash", table_name, ["token_hash"], unique=True)
        op.create_index(f"ix_{table_name}_expires_at", table_name, ["expires_at"])

    roles = [
        {"id": _id(), "name": "user", "description": "Registered commuter", "created_at": now},
        {"id": _id(), "name": "moderator", "description": "Community report moderator", "created_at": now},
        {"id": _id(), "name": "admin", "description": "Application administrator", "created_at": now},
        {"id": _id(), "name": "super_admin", "description": "Privileged administrator manager", "created_at": now},
    ]
    permissions = [
        {"id": _id(), "name": "profile:read", "description": "Read own profile", "created_at": now},
        {"id": _id(), "name": "profile:write", "description": "Update own profile", "created_at": now},
        {"id": _id(), "name": "reports:create", "description": "Submit a community report", "created_at": now},
        {"id": _id(), "name": "reports:read_own", "description": "Read own reports", "created_at": now},
        {"id": _id(), "name": "reports:moderate", "description": "Review community reports", "created_at": now},
        {"id": _id(), "name": "transport:manage", "description": "Manage transport data", "created_at": now},
        {"id": _id(), "name": "users:manage", "description": "Manage users and roles", "created_at": now},
        {"id": _id(), "name": "admins:manage", "description": "Manage privileged administrators", "created_at": now},
    ]
    roles_table = sa.table(
        "roles",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("name", sa.String(32)),
        sa.column("description", sa.String(255)),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    permissions_table = sa.table(
        "permissions",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("name", sa.String(80)),
        sa.column("description", sa.String(255)),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(roles_table, roles)
    op.bulk_insert(permissions_table, permissions)

    role_by_name = {row["name"]: row["id"] for row in roles}
    permission_by_name = {row["name"]: row["id"] for row in permissions}
    assignments = {
        "user": ["profile:read", "profile:write", "reports:create", "reports:read_own"],
        "moderator": ["profile:read", "profile:write", "reports:create", "reports:read_own", "reports:moderate"],
        "admin": ["profile:read", "profile:write", "reports:create", "reports:read_own", "reports:moderate", "transport:manage", "users:manage"],
        "super_admin": list(permission_by_name),
    }
    role_permissions = [
        {"id": _id(), "role_id": role_by_name[role], "permission_id": permission_by_name[permission], "assigned_at": now}
        for role, permission_names in assignments.items()
        for permission in permission_names
    ]
    role_permissions_table = sa.table(
        "role_permissions",
        sa.column("id", postgresql.UUID(as_uuid=True)),
        sa.column("role_id", postgresql.UUID(as_uuid=True)),
        sa.column("permission_id", postgresql.UUID(as_uuid=True)),
        sa.column("assigned_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(role_permissions_table, role_permissions)


def downgrade() -> None:
    for table_name in ("password_reset_tokens", "email_verification_tokens", "auth_sessions", "role_permissions", "user_roles", "permissions", "roles", "users"):
        op.drop_table(table_name)
