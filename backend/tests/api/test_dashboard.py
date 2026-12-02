from datetime import date, timedelta

from app.db.session import SessionLocal
from app.models import Task


def setup_data(client, make_user):
    asha, ravi, meera = make_user("Asha"), make_user("Ravi"), make_user("Meera")
    a = client.post("/api/projects", json={"name": "Alpha"}, headers=asha["headers"]).json()["data"]
    b = client.post("/api/projects", json={"name": "Beta"}, headers=asha["headers"]).json()["data"]
    client.post("/api/projects", json={"name": "Hidden"}, headers=meera["headers"])
    client.post(
        f"/api/projects/{a['id']}/members", json={"email": ravi["email"]}, headers=asha["headers"]
    )

    def task(pid, title, assignee=None):
        body = {"title": title, "description": "Details", "assignee_id": assignee}
        body["due_date"] = (date.today() + timedelta(days=3)).isoformat()
        r = client.post(f"/api/projects/{pid}/tasks", json=body, headers=asha["headers"])
        return r.json()["data"]

    t1 = task(a["id"], "First", ravi["id"])
    task(a["id"], "Second", ravi["id"])
    t3 = task(b["id"], "Third", asha["id"])
    client.patch(f"/api/tasks/{t3['id']}", json={"status": "completed"}, headers=asha["headers"])
    with SessionLocal() as db:
        db.get(Task, t1["id"]).due_date = date.today() - timedelta(days=2)
        db.commit()
    return asha, ravi, meera, a


def test_stats_for_owner(client, make_user):
    asha, *_ = setup_data(client, make_user)
    data = client.get("/api/dashboard/stats", headers=asha["headers"]).json()["data"]
    assert data["stats"] == {
        "total_projects": 2,
        "active_projects": 1,
        "total_tasks": 3,
        "completed_tasks": 1,
        "pending_tasks": 2,
        "my_open_tasks": 0,
        "overdue_tasks": 1,
    }
    assert len(data["recent_projects"]) == 2
    assert len(data["recent_tasks"]) == 3


def test_stats_only_count_visible_projects(client, make_user):
    _, ravi, meera, _ = setup_data(client, make_user)
    ravi_stats = client.get("/api/dashboard/stats", headers=ravi["headers"]).json()["data"]["stats"]
    assert ravi_stats["total_projects"] == 1
    assert ravi_stats["total_tasks"] == 2
    assert ravi_stats["my_open_tasks"] == 2
    r = client.get("/api/dashboard/stats", headers=meera["headers"])
    meera_stats = r.json()["data"]["stats"]
    assert meera_stats["total_tasks"] == 0
    assert meera_stats["total_projects"] == 1


def test_empty_dashboard(client, make_user):
    user = make_user()
    data = client.get("/api/dashboard/stats", headers=user["headers"]).json()["data"]
    assert data["stats"]["total_projects"] == 0
    assert data["recent_projects"] == [] and data["recent_tasks"] == []


def test_dashboard_requires_login(client):
    assert client.get("/api/dashboard/stats").status_code == 401


def test_activity_timeline(client, make_user):
    asha, ravi, meera, a = setup_data(client, make_user)
    r = client.get(f"/api/projects/{a['id']}/activity", headers=ravi["headers"]).json()
    actions = [item["action"] for item in r["data"]]
    assert actions[-1] == "project.created"
    assert "member.added" in actions
    assert actions.count("task.created") == 2
    assert r["data"][0]["actor"]["name"] == "Asha"
    denied = client.get(f"/api/projects/{a['id']}/activity", headers=meera["headers"])
    assert denied.status_code == 403


def test_status_change_is_logged(client, make_user):
    asha, ravi, _, a = setup_data(client, make_user)
    tasks = client.get(f"/api/projects/{a['id']}/tasks", headers=ravi["headers"]).json()
    task_id = tasks["data"][0]["id"]
    client.patch(f"/api/tasks/{task_id}", json={"status": "in_progress"}, headers=ravi["headers"])
    activity = client.get(f"/api/projects/{a['id']}/activity", headers=asha["headers"]).json()
    latest = activity["data"][0]
    assert latest["action"] == "task.status_changed"
    assert latest["details"]["old"] == "todo" and latest["details"]["new"] == "in_progress"
