from datetime import date, timedelta

import fakeredis
import pytest
from rq import Queue

from app import jobs
from app.core import mailer
from app.db.session import SessionLocal
from app.models import Task


@pytest.fixture(autouse=True)
def empty_outbox():
    mailer.outbox.clear()
    yield
    mailer.outbox.clear()


@pytest.fixture
def team(client, make_user):
    owner, member = make_user("Asha"), make_user("Ravi")
    pid = client.post("/api/projects", json={"name": "Launch"}, headers=owner["headers"]).json()[
        "data"
    ]["id"]
    client.post(
        f"/api/projects/{pid}/members", json={"email": member["email"]}, headers=owner["headers"]
    )
    return owner, member, pid


def subjects():
    return [(m["To"], m["Subject"]) for m in mailer.outbox]


def test_member_gets_email_when_added(team):
    _, member, _ = team
    assert subjects() == [(member["email"], "You were added to Launch")]
    assert "Asha added you" in mailer.outbox[0].get_content()


def test_assignee_gets_email(client, team):
    owner, member, pid = team
    mailer.outbox.clear()
    body = {"title": "Draft copy", "assignee_id": member["id"]}
    client.post(f"/api/projects/{pid}/tasks", json=body, headers=owner["headers"])
    assert subjects() == [(member["email"], "New task: Draft copy")]


def test_no_email_when_assigning_yourself(client, team):
    owner, _, pid = team
    mailer.outbox.clear()
    body = {"title": "My own task", "assignee_id": owner["id"]}
    client.post(f"/api/projects/{pid}/tasks", json=body, headers=owner["headers"])
    assert mailer.outbox == []


def test_reassignment_emails_new_assignee_only_once(client, team):
    owner, member, pid = team
    task = client.post(
        f"/api/projects/{pid}/tasks", json={"title": "Unassigned"}, headers=owner["headers"]
    ).json()["data"]
    mailer.outbox.clear()
    url = f"/api/tasks/{task['id']}"
    client.patch(url, json={"assignee_id": member["id"]}, headers=owner["headers"])
    client.patch(url, json={"priority": "high"}, headers=owner["headers"])
    assert subjects() == [(member["email"], "New task: Unassigned")]


def test_due_reminders_sent_once(client, team):
    owner, member, pid = team
    soon = (date.today() + timedelta(days=1)).isoformat()
    later = (date.today() + timedelta(days=9)).isoformat()
    for title, due in (("Soon", soon), ("Later", later)):
        body = {"title": title, "due_date": due, "assignee_id": member["id"]}
        client.post(f"/api/projects/{pid}/tasks", json=body, headers=owner["headers"])
    mailer.outbox.clear()
    assert jobs.send_due_reminders() == 1
    assert subjects() == [(member["email"], "Due soon: Soon")]
    assert jobs.send_due_reminders() == 0


def test_moving_due_date_rearms_reminder(client, team):
    owner, member, pid = team
    soon = (date.today() + timedelta(days=1)).isoformat()
    body = {"title": "Soon", "due_date": soon, "assignee_id": member["id"]}
    task = client.post(f"/api/projects/{pid}/tasks", json=body, headers=owner["headers"]).json()[
        "data"
    ]
    jobs.send_due_reminders()
    client.patch(
        f"/api/tasks/{task['id']}",
        json={"due_date": date.today().isoformat()},
        headers=owner["headers"],
    )
    with SessionLocal() as db:
        assert db.get(Task, task["id"]).reminder_sent_at is None
    assert jobs.send_due_reminders() == 1


def test_failing_email_does_not_break_the_request(client, team, monkeypatch):
    owner, member, pid = team

    def broken(*_):
        raise ConnectionRefusedError("smtp down")

    monkeypatch.setattr(jobs, "send_email", broken)
    body = {"title": "Still saved", "assignee_id": member["id"]}
    r = client.post(f"/api/projects/{pid}/tasks", json=body, headers=owner["headers"])
    assert r.status_code == 201


def test_jobs_go_to_the_queue_when_redis_is_set(monkeypatch):
    redis = fakeredis.FakeRedis()
    monkeypatch.setattr(jobs, "get_queue_connection", lambda: redis)
    jobs.enqueue(jobs.notify_task_assigned, 1, 2)
    queued = Queue(connection=redis).jobs
    assert [j.func_name for j in queued] == ["app.jobs.notify_task_assigned"]
    assert queued[0].args == (1, 2)
