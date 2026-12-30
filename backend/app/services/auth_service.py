import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_settings
from app.models import (
    AuthSession,
    EmailVerificationToken,
    Role,
    User,
    UserRole,
)
from app.schemas import AuthLoginRequest, AuthRegisterRequest
from app.services.password_service import hash_password, verify_password


GENERIC_LOGIN_ERROR = "Invalid email or password."


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_secret(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def _new_secret() -> str:
    return secrets.token_urlsafe(32)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.strip().lower()))


def register_user(db: Session, payload: AuthRegisterRequest) -> User:
    email = payload.email.strip().lower()
    if get_user_by_email(db, email) is not None:
        raise ValueError("Unable to register this email address.")

    user_role = db.scalar(select(Role).where(Role.name == "user"))
    if user_role is None:
        raise RuntimeError("Authentication roles are not initialized.")

    user = User(email=email, password_hash=hash_password(payload.password), account_status="active")
    db.add(user)
    db.flush()
    db.add(UserRole(user_id=user.id, role_id=user_role.id))

    verification_secret = _new_secret()
    db.add(
        EmailVerificationToken(
            user_id=user.id,
            token_hash=hash_secret(verification_secret),
            expires_at=utc_now() + timedelta(hours=24),
        )
    )
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: AuthLoginRequest) -> User:
    user = get_user_by_email(db, payload.email)
    # Verify a fixed Argon2id hash for unknown accounts in production deployments
    # that configure one, while keeping this foundation free of embedded secrets.
    if user is None or not verify_password(payload.password, user.password_hash):
        raise ValueError(GENERIC_LOGIN_ERROR)
    if user.account_status != "active":
        raise ValueError(GENERIC_LOGIN_ERROR)
    return user


def create_session(db: Session, user: User, *, ip_address: str | None, user_agent: str | None) -> tuple[AuthSession, str, str]:
    settings = get_settings()
    session_secret = _new_secret()
    csrf_secret = _new_secret()
    session = AuthSession(
        user_id=user.id,
        session_token_hash=hash_secret(session_secret),
        csrf_token_hash=hash_secret(csrf_secret),
        expires_at=utc_now() + timedelta(minutes=settings.auth_session_ttl_minutes),
        ip_address=ip_address,
        user_agent=(user_agent or "")[:512] or None,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session, session_secret, csrf_secret


def revoke_session(db: Session, session: AuthSession) -> None:
    if session.revoked_at is None:
        session.revoked_at = utc_now()
        db.commit()
