from dataclasses import dataclass
from datetime import datetime, timezone
import secrets

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.database import get_db, get_settings
from app.models import AuthSession, Permission, RolePermission, User, UserRole
from app.services.auth_service import hash_secret


@dataclass(frozen=True)
class AuthContext:
    user: User
    session: AuthSession


@dataclass(frozen=True)
class AuthorizationContext:
    """Authenticated actor context, including temporary legacy-admin provenance."""

    auth: AuthContext | None
    actor: str
    legacy_token: bool = False


def _unauthenticated() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required.",
        headers={"WWW-Authenticate": "Cookie"},
    )


def resolve_current_auth(request: Request, db: Session) -> AuthContext:
    settings = get_settings()
    raw_token = request.cookies.get(settings.auth_session_cookie_name)
    if not raw_token:
        raise _unauthenticated()

    session = db.scalar(
        select(AuthSession).where(
            AuthSession.session_token_hash == hash_secret(raw_token),
            AuthSession.revoked_at.is_(None),
        )
    )
    now = datetime.now(timezone.utc)
    if session is None or session.expires_at <= now:
        if session is not None and session.revoked_at is None:
            session.revoked_at = now
            db.commit()
        raise _unauthenticated()

    user = db.get(User, session.user_id)
    if user is None or user.account_status != "active":
        raise _unauthenticated()
    return AuthContext(user=user, session=session)


def current_auth_dependency(
    request: Request,
    db: Session = Depends(get_db),
) -> AuthContext:
    return resolve_current_auth(request, db)


def _check_csrf(request: Request, auth: AuthContext, x_csrf_token: str | None) -> None:
    csrf_cookie = request.cookies.get(get_settings().auth_csrf_cookie_name)
    if not csrf_cookie or not x_csrf_token or not secrets.compare_digest(csrf_cookie, x_csrf_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")
    if not secrets.compare_digest(hash_secret(csrf_cookie), auth.session.csrf_token_hash):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")


def _legacy_admin_context(request: Request) -> AuthorizationContext | None:
    # The import is intentionally local: the accessibility router owns the
    # existing compatibility setting and its tests monkeypatch that provider.
    from app.routers.accessibility import get_settings as get_legacy_settings

    settings = get_legacy_settings()
    configured = getattr(settings, "admin_api_token", "").strip()
    enabled = getattr(settings, "legacy_admin_token_enabled", True)
    supplied = request.headers.get("X-Admin-Token")
    if enabled and not configured:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Legacy administrative authentication is disabled until ADMIN_API_TOKEN is configured.",
        )
    if enabled and configured and supplied and secrets.compare_digest(supplied, configured):
        return AuthorizationContext(auth=None, actor="legacy-admin", legacy_token=True)
    if enabled and configured:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing administrative credentials.")
    return None


def require_permission(
    permission_name: str,
    *,
    csrf: bool = False,
    allow_legacy_admin_token: bool = False,
):
    """Build a reusable server-side permission dependency."""

    def dependency(
        request: Request,
        x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
        db: Session = Depends(get_db),
    ) -> AuthorizationContext:
        try:
            auth = resolve_current_auth(request, db)
        except HTTPException:
            auth = None

        if auth is not None:
            has_permission = db.scalar(
                select(
                    exists().where(
                        UserRole.user_id == auth.user.id,
                        UserRole.role_id == RolePermission.role_id,
                        RolePermission.permission_id == Permission.id,
                        Permission.name == permission_name,
                    )
                )
            )
            if not has_permission:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")
            if csrf and request.method.upper() in {"POST", "PUT", "PATCH", "DELETE"}:
                _check_csrf(request, auth, x_csrf_token)
            return AuthorizationContext(auth=auth, actor=auth.user.email)

        if allow_legacy_admin_token:
            legacy = _legacy_admin_context(request)
            if legacy is not None:
                return legacy
        raise _unauthenticated()

    return dependency


def require_csrf(
    request: Request,
    x_csrf_token: str | None = Header(default=None, alias="X-CSRF-Token"),
    db: Session = Depends(get_db),
) -> AuthContext:
    """Double-submit CSRF check for cookie-authenticated state changes."""
    auth = resolve_current_auth(request, db)
    _check_csrf(request, auth, x_csrf_token)
    return auth
