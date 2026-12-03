import re

import pytest

from app.core.rate_limit import limiter
from app.main import app

PUBLIC = {
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/refresh"),
    ("POST", "/api/auth/logout"),
    ("GET", "/api/health"),
}

PROTECTED = [
    (method.upper(), path)
    for path, operations in app.openapi()["paths"].items()
    for method in operations
    if (method.upper(), path) not in PUBLIC
]


@pytest.mark.parametrize("method,path", PROTECTED, ids=[f"{m} {p}" for m, p in PROTECTED])
def test_route_requires_login(client, method, path):
    url = re.sub(r"\{[^}]+\}", "1", path)
    r = client.request(method, url, json={})
    assert r.status_code == 401, f"{method} {path} answered {r.status_code}"


def test_every_route_is_known():
    assert len(PROTECTED) >= 17


@pytest.fixture
def rate_limited():
    limiter.reset()
    limiter.enabled = True
    yield
    limiter.enabled = False
    limiter.reset()


def test_login_is_rate_limited(client, rate_limited):
    body = {"email": "someone@example.com", "password": "wrong-password"}
    codes = [client.post("/api/auth/login", json=body).status_code for _ in range(21)]
    assert codes[:20] == [401] * 20
    assert codes[20] == 429
    last = client.post("/api/auth/login", json=body)
    assert last.json()["error"]["code"] == "RATE_LIMITED"
    assert last.headers["retry-after"] == "60"


def test_security_sensitive_fields_never_returned(client, make_user):
    user = make_user()
    for path in ("/api/auth/me", "/api/projects", "/api/dashboard/stats"):
        assert "password" not in client.get(path, headers=user["headers"]).text
