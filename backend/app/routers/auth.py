from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db, get_settings
from app.dependencies import AuthContext, current_auth_dependency, require_csrf
from app.schemas import (
    AuthLoginRequest,
    AuthMessageResponse,
    AuthRegisterRequest,
    AuthUserResponse,
)
from app.services.auth_service import (
    authenticate_user,
    create_session,
    register_user,
    revoke_session,
)
from app.services.rate_limiter import SlidingWindowRateLimiter, get_client_ip

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
_auth_rate_limiter: SlidingWindowRateLimiter | None = None


def _get_auth_rate_limiter() -> SlidingWindowRateLimiter:
    global _auth_rate_limiter
    if _auth_rate_limiter is None:
        _auth_rate_limiter = SlidingWindowRateLimiter(get_settings().auth_rate_limit_per_minute)
    return _auth_rate_limiter


def enforce_auth_rate_limit(request: Request) -> None:
    _get_auth_rate_limiter().check(get_client_ip(request))


def _user_response(user) -> AuthUserResponse:
    return AuthUserResponse(
        id=user.id,
        email=user.email,
        account_status=user.account_status,
        email_verified=user.email_verified,
        created_at=user.created_at,
    )


def _set_session_cookies(response: Response, session_secret: str, csrf_secret: str) -> None:
    settings = get_settings()
    same_site = settings.auth_cookie_samesite.lower()
    if same_site not in {"lax", "strict", "none"}:
        same_site = "lax"
    secure = settings.auth_cookie_secure or settings.app_env.lower() == "production"
    if same_site == "none" and not secure:
        same_site = "lax"
    response.set_cookie(
        key=settings.auth_session_cookie_name,
        value=session_secret,
        httponly=True,
        secure=secure,
        samesite=same_site,
        max_age=settings.auth_session_ttl_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=settings.auth_csrf_cookie_name,
        value=csrf_secret,
        httponly=False,
        secure=secure,
        samesite=same_site,
        max_age=settings.auth_session_ttl_minutes * 60,
        path="/",
    )


def _clear_session_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(settings.auth_session_cookie_name, path="/")
    response.delete_cookie(settings.auth_csrf_cookie_name, path="/")


@router.post(
    "/register",
    response_model=AuthMessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def register(payload: AuthRegisterRequest, db: Session = Depends(get_db)) -> AuthMessageResponse:
    try:
        user = register_user(db, payload)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except RuntimeError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except (IntegrityError, SQLAlchemyError) as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Unable to register account.") from exc

    return AuthMessageResponse(
        message="Registration successful. Verify your email before using account recovery.",
        user=_user_response(user),
    )


@router.post("/login", response_model=AuthMessageResponse, dependencies=[Depends(enforce_auth_rate_limit)])
def login(
    payload: AuthLoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    try:
        user = authenticate_user(db, payload)
        _, session_secret, csrf_secret = create_session(
            db,
            user,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Authentication service unavailable.") from exc

    _set_session_cookies(response, session_secret, csrf_secret)
    return AuthMessageResponse(message="Login successful.", user=_user_response(user))


@router.post("/logout", response_model=AuthMessageResponse)
def logout(
    response: Response,
    auth: AuthContext = Depends(require_csrf),
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    revoke_session(db, auth.session)
    _clear_session_cookies(response)
    return AuthMessageResponse(message="Logout successful.")


@router.get("/me", response_model=AuthUserResponse)
def me(auth: AuthContext = Depends(current_auth_dependency)) -> AuthUserResponse:
    return _user_response(auth.user)
