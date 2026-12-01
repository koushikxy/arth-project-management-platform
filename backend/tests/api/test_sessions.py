from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.core.security import hash_token
from app.db.session import SessionLocal
from app.models import RefreshToken
from tests.conftest import PASSWORD

XHR = {"X-Requested-With": "XMLHttpRequest"}


def login(client, make_user):
    user = make_user()
    client.cookies.clear()
    r = client.post("/api/auth/login", json={"email": user["email"], "password": PASSWORD})
    return r


def test_login_sets_httponly_refresh_cookie(client, make_user):
    r = login(client, make_user)
    cookie = r.headers["set-cookie"].lower()
    assert "refresh_token=" in cookie
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/api/auth" in cookie


def test_refresh_returns_new_tokens_and_rotates(client, make_user):
    login(client, make_user)
    old = client.cookies.get("refresh_token")
    r = client.post("/api/auth/refresh", headers=XHR)
    assert r.status_code == 200
    assert r.json()["data"]["access_token"]
    assert client.cookies.get("refresh_token") != old


def test_refresh_requires_xhr_header(client, make_user):
    login(client, make_user)
    assert client.post("/api/auth/refresh").status_code == 403


def test_refresh_without_cookie(client):
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401


def test_reusing_old_refresh_token_revokes_family(client, make_user):
    login(client, make_user)
    old = client.cookies.get("refresh_token")
    client.post("/api/auth/refresh", headers=XHR)
    current = client.cookies.get("refresh_token")

    client.cookies.set("refresh_token", old, path="/api/auth")
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401

    client.cookies.set("refresh_token", current, path="/api/auth")
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401


def test_expired_refresh_token(client, make_user):
    login(client, make_user)
    with SessionLocal() as db:
        db.execute(update(RefreshToken).values(expires_at=datetime.now(UTC) - timedelta(minutes=1)))
        db.commit()
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401


def test_logout_revokes_session(client, make_user):
    login(client, make_user)
    token = client.cookies.get("refresh_token")
    r = client.post("/api/auth/logout", headers=XHR)
    assert r.status_code == 204
    with SessionLocal() as db:
        stored = db.scalar(select(RefreshToken).where(RefreshToken.token_hash == hash_token(token)))
        assert stored.revoked_at is not None
    client.cookies.set("refresh_token", token, path="/api/auth")
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401


def test_logout_without_session_is_fine(client):
    assert client.post("/api/auth/logout", headers=XHR).status_code == 204
