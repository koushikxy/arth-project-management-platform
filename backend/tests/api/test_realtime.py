import json

import pytest
from starlette.websockets import WebSocketDisconnect


@pytest.fixture
def team(client, make_user):
    owner, outsider = make_user("Asha"), make_user("Meera")
    r = client.post("/api/projects", json={"name": "Launch"}, headers=owner["headers"])
    return owner, outsider, r.json()["data"]["id"]


def token_of(user):
    return user["headers"]["Authorization"].split()[1]


def test_member_receives_task_events(client, team):
    owner, _, pid = team
    with client.websocket_connect("/api/ws") as ws:
        ws.send_text(json.dumps({"token": token_of(owner), "project_id": pid}))
        assert json.loads(ws.receive_text()) == {"type": "ready", "project_id": pid}
        task = client.post(
            f"/api/projects/{pid}/tasks", json={"title": "Live one"}, headers=owner["headers"]
        ).json()["data"]
        event = json.loads(ws.receive_text())
        assert event == {
            "type": "task.created",
            "project_id": pid,
            "task_id": task["id"],
            "actor_id": owner["id"],
        }
        client.patch(
            f"/api/tasks/{task['id']}", json={"status": "in_progress"}, headers=owner["headers"]
        )
        assert json.loads(ws.receive_text())["type"] == "task.updated"


def test_events_carry_no_task_content(client, team):
    owner, _, pid = team
    with client.websocket_connect("/api/ws") as ws:
        ws.send_text(json.dumps({"token": token_of(owner), "project_id": pid}))
        ws.receive_text()
        client.post(
            f"/api/projects/{pid}/tasks",
            json={"title": "Secret plan", "description": "Private details"},
            headers=owner["headers"],
        )
        raw = ws.receive_text()
        assert "Secret plan" not in raw and "Private details" not in raw


def close_code(client, message):
    with client.websocket_connect("/api/ws") as ws:
        ws.send_text(message)
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
    return exc.value.code


def test_non_member_is_refused(client, team):
    _, outsider, pid = team
    assert close_code(client, json.dumps({"token": token_of(outsider), "project_id": pid})) == 4403


def test_bad_token_is_refused(client, team):
    _, _, pid = team
    assert close_code(client, json.dumps({"token": "not-a-jwt", "project_id": pid})) == 4401


def test_garbage_first_message_is_refused(client, team):
    assert close_code(client, "hello") == 4401


def test_missing_project_is_refused(client, team):
    owner, _, _ = team
    assert close_code(client, json.dumps({"token": token_of(owner), "project_id": 9999})) == 4403


def test_removed_member_is_disconnected(client, team, make_user):
    owner, _, pid = team
    ravi = make_user("Ravi")
    client.post(
        f"/api/projects/{pid}/members", json={"email": ravi["email"]}, headers=owner["headers"]
    )
    with client.websocket_connect("/api/ws") as ws:
        ws.send_text(json.dumps({"token": token_of(ravi), "project_id": pid}))
        ws.receive_text()
        client.delete(f"/api/projects/{pid}/members/{ravi['id']}", headers=owner["headers"])
        assert json.loads(ws.receive_text())["type"] == "member.removed"
        with pytest.raises(WebSocketDisconnect) as exc:
            ws.receive_text()
    assert exc.value.code == 4403
