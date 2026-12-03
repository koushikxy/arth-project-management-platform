from sqlalchemy import select

from app.db.session import SessionLocal
from app.models import AuditEvent
from tests.conftest import PASSWORD

XHR = {"X-Requested-With": "XMLHttpRequest"}


def events_for(user_id):
    with SessionLocal() as db:
        return db.scalars(
            select(AuditEvent.event).where(AuditEvent.user_id == user_id).order_by(AuditEvent.id)
        ).all()


def test_signup_and_login_are_recorded(client, make_user):
    user = make_user()
    assert events_for(user["id"]) == ["account.created", "login.succeeded"]


def test_failed_login_is_recorded_on_the_account(client, make_user):
    user = make_user()
    client.post("/api/auth/login", json={"email": user["email"], "password": "wrong-password1"})
    assert events_for(user["id"])[-1] == "login.failed"


def test_unknown_email_failure_has_no_user(client):
    client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "x" * 12})
    with SessionLocal() as db:
        event = db.scalar(select(AuditEvent).order_by(AuditEvent.id.desc()))
    assert event.event == "login.failed" and event.user_id is None
    assert "ghost" not in str(event.details)


def test_logout_and_token_reuse_are_recorded(client, make_user):
    user = make_user()
    client.cookies.clear()
    client.post("/api/auth/login", json={"email": user["email"], "password": PASSWORD})
    old = client.cookies.get("refresh_token")
    client.post("/api/auth/refresh", headers=XHR)
    client.cookies.set("refresh_token", old, path="/api/auth")
    client.post("/api/auth/refresh", headers=XHR)
    assert events_for(user["id"])[-1] == "session.reuse_detected"
    client.cookies.clear()
    client.post("/api/auth/login", json={"email": user["email"], "password": PASSWORD})
    client.post("/api/auth/logout", headers=XHR)
    assert events_for(user["id"])[-1] == "logout"


def test_user_sees_only_their_own_events(client, make_user):
    asha, ravi = make_user("Asha"), make_user("Ravi")
    r = client.get("/api/auth/activity", headers=asha["headers"]).json()
    assert [e["event"] for e in r["data"]] == ["login.succeeded", "account.created"]
    assert r["meta"]["total"] == 2
    other = client.get("/api/auth/activity", headers=ravi["headers"]).json()
    assert other["meta"]["total"] == 2


def test_activity_needs_login(client):
    assert client.get("/api/auth/activity").status_code == 401
