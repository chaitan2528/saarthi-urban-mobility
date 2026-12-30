"""Idempotently provision development-only authentication test accounts.

Credentials are supplied through environment variables at execution time and
are never printed. This script refuses to run outside APP_ENV=development.
"""

from datetime import datetime, timezone
import os
import sys

from fastapi.testclient import TestClient
from sqlalchemy import inspect, select

from app.database import SessionLocal, engine, get_settings
from app.main import app
from app.models import Permission, Role, RolePermission, User, UserRole
from app.schemas import AuthRegisterRequest
from app.services.admin_service import assign_role, provision_super_admin
from app.services.auth_service import get_user_by_email, register_user


ACCOUNTS = (
    ("user.test@saarthi.dev", "SAARTHI_TEST_USER_PASSWORD", "user"),
    ("moderator.test@saarthi.dev", "SAARTHI_TEST_MODERATOR_PASSWORD", "moderator"),
    ("admin.test@saarthi.dev", "SAARTHI_TEST_ADMIN_PASSWORD", "admin"),
    ("superadmin.test@saarthi.dev", "SAARTHI_TEST_SUPERADMIN_PASSWORD", "super_admin"),
)
REQUIRED_TABLES = {
    "users",
    "roles",
    "permissions",
    "user_roles",
    "role_permissions",
    "auth_sessions",
    "email_verification_tokens",
    "password_reset_tokens",
    "admin_audit_logs",
}


def role_names(db, user_id) -> set[str]:
    return set(
        db.scalars(
            select(Role.name)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user_id)
        ).all()
    )


def permissions_for_role(db, role_name: str) -> set[str]:
    return set(
        db.scalars(
            select(Permission.name)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(Role, Role.id == RolePermission.role_id)
            .where(Role.name == role_name)
        ).all()
    )


def main() -> int:
    settings = get_settings()
    if settings.app_env.lower() != "development":
        print("REFUSED: APP_ENV is not development.")
        return 2

    passwords = {env_name: os.environ.get(env_name, "") for _, env_name, _ in ACCOUNTS}
    missing = [env_name for env_name, value in passwords.items() if not value]
    if missing:
        print("REFUSED: required test password environment variables are missing.")
        return 2

    table_names = set(inspect(engine).get_table_names())
    if not REQUIRED_TABLES.issubset(table_names):
        print("REFUSED: authentication/RBAC tables are incomplete.")
        return 2

    role_catalog = set()
    db = SessionLocal()
    creation: dict[str, str] = {}
    try:
        role_catalog = set(db.scalars(select(Role.name)).all())
        expected_roles = {role for _, _, role in ACCOUNTS}
        if not expected_roles.issubset(role_catalog):
            print("REFUSED: seeded authentication roles are incomplete.")
            return 2

        # Create ordinary accounts through the existing registration service.
        # Registration assigns the base USER role and Argon2id-hashes the password.
        users: dict[str, User] = {}
        for email, env_name, _ in ACCOUNTS:
            user = get_user_by_email(db, email)
            if user is None:
                user = register_user(
                    db,
                    AuthRegisterRequest(email=email, password=passwords[env_name]),
                )
                creation[email] = "created"
            else:
                creation[email] = "already existed; unchanged"
                if user.account_status != "active":
                    print(f"FAILED: {email} exists but is not active; no changes made to it.")
                    return 1
            users[email] = user

        # Controlled development provisioning: the existing Super Admin service
        # requires an allowlist and verified ownership. The allowlist is process-
        # local and the newly created development account is marked verified only
        # for this controlled fixture setup; .env and production behavior remain untouched.
        super_email = "superadmin.test@saarthi.dev"
        settings.admin_emails = super_email
        super_user = users[super_email]
        if creation[super_email] == "created":
            super_user.email_verified_at = datetime.now(timezone.utc)
            db.commit()
        provision_super_admin(db, email=super_email)
        db.refresh(super_user)

        for email, _, role_name in ACCOUNTS:
            user = users[email]
            if role_name == "super_admin":
                continue
            if role_name == "user" and "user" in role_names(db, user.id):
                continue
            assign_role(db, actor_user=super_user, target_user_id=user.id, role_name=role_name)

        for email, _, intended_role in ACCOUNTS:
            user = users[email]
            assigned = role_names(db, user.id)
            if intended_role not in assigned:
                print(f"FAILED: {email} did not receive role {intended_role}.")
                return 1
            print(f"ACCOUNT {email} | {creation[email]} | role={intended_role} | assigned={','.join(sorted(assigned))} | permissions={len(permissions_for_role(db, intended_role))}")
    except Exception as exc:
        db.rollback()
        print(f"FAILED during provisioning: {exc.__class__.__name__}")
        return 1
    finally:
        db.close()

    # Exercise the real FastAPI authentication endpoint; credentials are never
    # included in output or response logging.
    verification_failed = False
    with TestClient(app) as client:
        for email, env_name, _ in ACCOUNTS:
            response = client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": passwords[env_name]},
            )
            ok = response.status_code == 200 and response.json().get("user", {}).get("email") == email
            print(f"LOGIN {email} | status={response.status_code} | verified={'yes' if ok else 'no'}")
            verification_failed = verification_failed or not ok
    return 1 if verification_failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
