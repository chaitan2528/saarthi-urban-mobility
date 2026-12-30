from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from fastapi.testclient import TestClient

from app.database import get_db
from app.dependencies import AuthContext
from app.main import app
from app.services.password_service import hash_password, verify_password


client = TestClient(app)


def teardown_function():
    app.dependency_overrides.clear()
    client.cookies.clear()


def fake_user():
    return SimpleNamespace(
        id=uuid4(),
        email="commuter@example.com",
        account_status="active",
        email_verified=False,
        email_verified_at=None,
        created_at=datetime.now(timezone.utc),
    )


def test_argon2id_hashing_and_verification():
    password_hash = hash_password("Correct Horse Battery")

    assert password_hash.startswith("$argon2id$")
    assert verify_password("Correct Horse Battery", password_hash)
    assert not verify_password("wrong password", password_hash)
    assert password_hash != "Correct Horse Battery"


def test_register_returns_safe_profile_and_never_token(monkeypatch):
    user = fake_user()
    monkeypatch.setattr("app.routers.auth.register_user", lambda db, payload: user)

    response = client.post(
        "/api/v1/auth/register",
        json={"email": "Commuter@Example.com", "password": "Correct Horse Battery"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user"]["email"] == "commuter@example.com"
    assert "password_hash" not in body
    assert "token" not in body
    assert "session" not in body


def test_login_sets_http_only_session_and_csrf_cookies(monkeypatch):
    user = fake_user()
    monkeypatch.setattr("app.routers.auth.authenticate_user", lambda db, payload: user)
    monkeypatch.setattr(
        "app.routers.auth.create_session",
        lambda db, user, ip_address, user_agent: (SimpleNamespace(), "session-secret", "csrf-secret"),
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "commuter@example.com", "password": "Correct Horse Battery"},
    )

    assert response.status_code == 200
    cookies = response.headers.get_list("set-cookie")
    session_cookie = next(value for value in cookies if value.startswith("saarthi_session="))
    csrf_cookie = next(value for value in cookies if value.startswith("saarthi_csrf="))
    assert "HttpOnly" in session_cookie
    assert "HttpOnly" not in csrf_cookie
    assert "Max-Age=" in session_cookie
    assert "SameSite=lax" in session_cookie


def test_unknown_account_returns_generic_login_error(monkeypatch):
    monkeypatch.setattr(
        "app.routers.auth.authenticate_user",
        lambda db, payload: (_ for _ in ()).throw(ValueError("Invalid email or password.")),
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "unknown@example.com", "password": "wrong password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_me_requires_authentication():
    app.dependency_overrides[get_db] = lambda: object()
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required."


def test_logout_requires_csrf_token(monkeypatch):
    context = AuthContext(user=fake_user(), session=SimpleNamespace())
    monkeypatch.setattr("app.dependencies.resolve_current_auth", lambda request, db: context)

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 403
    assert response.json()["detail"] == "CSRF validation failed."


def test_logout_revokes_session_and_clears_cookies(monkeypatch):
    context = AuthContext(user=fake_user(), session=SimpleNamespace(revoked_at=None))
    monkeypatch.setattr("app.dependencies.resolve_current_auth", lambda request, db: context)
    monkeypatch.setattr("app.dependencies.hash_secret", lambda value: "csrf-hash")
    context.session.csrf_token_hash = "csrf-hash"
    monkeypatch.setattr("app.routers.auth.revoke_session", lambda db, session: setattr(session, "revoked_at", datetime.now(timezone.utc)))
    app.dependency_overrides[get_db] = lambda: object()

    response = client.post(
        "/api/v1/auth/logout",
        cookies={"saarthi_csrf": "csrf-secret"},
        headers={"X-CSRF-Token": "csrf-secret"},
    )

    assert response.status_code == 200
    assert context.session.revoked_at is not None
    assert "Max-Age=0" in response.headers.get("set-cookie", "")
