from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from tests.conftest import PASSWORD


def register(client, **overrides):
    body = {"name": "Asha", "email": "asha@example.com", "password": PASSWORD, **overrides}
    return client.post("/api/auth/register", json=body)


def test_register_returns_user_without_hash(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["success"] is True
    assert body["data"]["email"] == "asha@example.com"
    assert "password_hash" not in body["data"]
    assert "password" not in body["data"]


def test_register_lowercases_email(client):
    r = register(client, email="Asha@Example.COM")
    assert r.json()["data"]["email"] == "asha@example.com"


def test_register_duplicate_email(client):
    register(client)
    r = register(client, email="ASHA@example.com")
    assert r.status_code == 409
    assert r.json()["error"]["code"] == "CONFLICT"


def test_register_invalid_email(client):
    r = register(client, email="not-an-email")
    assert r.status_code == 422
    assert r.json()["error"]["details"][0]["field"] == "email"


def test_register_missing_fields(client):
    r = client.post("/api/auth/register", json={"email": "a@example.com"})
    assert r.status_code == 422
    fields = {d["field"] for d in r.json()["error"]["details"]}
    assert {"name", "password"} <= fields


def test_register_short_password(client):
    assert register(client, password="short1").status_code == 422


def test_register_common_password(client):
    assert register(client, password="password1234").status_code == 422


def test_register_rejects_unknown_fields(client):
    assert register(client, is_admin=True).status_code == 422


def test_login_success(client):
    register(client)
    r = client.post("/api/auth/login", json={"email": "asha@example.com", "password": PASSWORD})
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "asha@example.com"


def test_login_wrong_password_and_unknown_email_look_the_same(client):
    register(client)
    wrong = client.post("/api/auth/login", json={"email": "asha@example.com", "password": "x" * 12})
    unknown = client.post("/api/auth/login", json={"email": "no@example.com", "password": "x" * 12})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me_requires_token(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_me_with_token(client, make_user):
    user = make_user()
    r = client.get("/api/auth/me", headers=user["headers"])
    assert r.status_code == 200
    assert r.json()["data"]["id"] == user["id"]


def test_tampered_token_rejected(client, make_user):
    user = make_user()
    token = user["headers"]["Authorization"][:-2] + "xx"
    r = client.get("/api/auth/me", headers={"Authorization": token})
    assert r.status_code == 401


def make_token(sub, **changes):
    now = datetime.now(UTC)
    payload = {"sub": str(sub), "iat": now, "exp": now + timedelta(minutes=5), "type": "access"}
    payload.update(changes)
    return jwt.encode(payload, get_settings().secret_key, algorithm="HS256")


def test_expired_token_rejected(client, make_user):
    user = make_user()
    token = make_token(user["id"], exp=datetime.now(UTC) - timedelta(seconds=1))
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_wrong_token_type_rejected(client, make_user):
    user = make_user()
    token = make_token(user["id"], type="refresh")
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_unsigned_token_rejected(client, make_user):
    user = make_user()
    now = datetime.now(UTC)
    payload = {"sub": str(user["id"]), "iat": now, "exp": now + timedelta(minutes=5)}
    token = jwt.encode(payload | {"type": "access"}, None, algorithm="none")
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_token_for_deleted_user_rejected(client):
    token = make_token(999999)
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401
