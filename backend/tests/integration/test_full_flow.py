from datetime import date, timedelta

from tests.conftest import PASSWORD

XHR = {"X-Requested-With": "XMLHttpRequest"}


def sign_up_and_log_in(client, name, email):
    body = {"name": name, "email": email, "password": PASSWORD}
    assert client.post("/api/auth/register", json=body).status_code == 201
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['data']['access_token']}"}, r.json()["data"]["user"]


def test_two_users_work_on_one_project(client):
    a_headers, a = sign_up_and_log_in(client, "Asha", "asha@example.com")
    b_headers, b = sign_up_and_log_in(client, "Ravi", "ravi@example.com")

    project = client.post(
        "/api/projects",
        json={"name": "Launch plan", "description": "Q1 launch"},
        headers=a_headers,
    ).json()["data"]
    pid = project["id"]
    assert client.get(f"/api/projects/{pid}", headers=b_headers).status_code == 403

    r = client.post(f"/api/projects/{pid}/members", json={"email": b["email"]}, headers=a_headers)
    assert r.status_code == 201
    assert client.get(f"/api/projects/{pid}", headers=b_headers).status_code == 200

    due = (date.today() + timedelta(days=5)).isoformat()
    task = client.post(
        f"/api/projects/{pid}/tasks",
        json={"title": "Draft announcement", "priority": "high", "due_date": due},
        headers=b_headers,
    ).json()["data"]
    tid = task["id"]

    r = client.patch(f"/api/tasks/{tid}", json={"status": "completed"}, headers=b_headers)
    assert r.status_code == 422

    r = client.patch(
        f"/api/tasks/{tid}",
        json={"assignee_id": b["id"], "description": "Blog post and email"},
        headers=b_headers,
    )
    assert r.status_code == 200
    r = client.patch(f"/api/tasks/{tid}", json={"status": "in_progress"}, headers=b_headers)
    assert r.status_code == 200

    assert client.delete(f"/api/tasks/{tid}", headers=a_headers).status_code == 403
    r = client.patch(f"/api/tasks/{tid}", json={"title": "Mine"}, headers=a_headers)
    assert r.status_code == 403

    r = client.patch(f"/api/tasks/{tid}", json={"status": "completed"}, headers=b_headers)
    assert r.status_code == 200
    assert r.json()["data"]["completed_at"]

    r = client.put(f"/api/projects/{pid}", json={"name": "Taken"}, headers=b_headers)
    assert r.status_code == 403
    assert client.delete(f"/api/projects/{pid}", headers=b_headers).status_code == 403

    stats = client.get("/api/dashboard/stats", headers=a_headers).json()["data"]["stats"]
    assert stats["completed_tasks"] == 1 and stats["pending_tasks"] == 0

    second = client.post(
        f"/api/projects/{pid}/tasks", json={"title": "Clean up"}, headers=a_headers
    ).json()["data"]
    assert client.delete(f"/api/tasks/{second['id']}", headers=a_headers).status_code == 204

    r = client.put(f"/api/projects/{pid}", json={"name": "Launch plan v2"}, headers=a_headers)
    assert r.status_code == 200

    assert client.post("/api/auth/logout", headers=XHR).status_code == 204
    assert client.post("/api/auth/refresh", headers=XHR).status_code == 401
