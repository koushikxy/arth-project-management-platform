from datetime import date, timedelta

import pytest

FUTURE = (date.today() + timedelta(days=7)).isoformat()


@pytest.fixture
def team(client, make_user):
    owner, member, assignee, outsider = (make_user(n) for n in ("Asha", "Ravi", "Kiran", "Meera"))
    r = client.post("/api/projects", json={"name": "Website relaunch"}, headers=owner["headers"])
    pid = r.json()["data"]["id"]
    for person in (member, assignee):
        client.post(
            f"/api/projects/{pid}/members",
            json={"email": person["email"]},
            headers=owner["headers"],
        )
    return {
        "pid": pid,
        "owner": owner,
        "member": member,
        "assignee": assignee,
        "outsider": outsider,
    }


def create_task(client, team, by="member", **fields):
    body = {
        "title": "Write landing copy",
        "description": "Hero and pricing sections",
        "priority": "high",
        "due_date": FUTURE,
        "assignee_id": team["assignee"]["id"],
    } | fields
    return client.post(f"/api/projects/{team['pid']}/tasks", json=body, headers=team[by]["headers"])


@pytest.fixture
def task(client, team):
    r = create_task(client, team)
    assert r.status_code == 201, r.text
    return r.json()["data"]


def patch(client, team, task_id, who, **fields):
    return client.patch(f"/api/tasks/{task_id}", json=fields, headers=team[who]["headers"])


@pytest.mark.parametrize(
    "path",
    [
        "/api/tasks/99999999999999999999",
        "/api/projects/3000000000",
        "/api/tasks?assignee=9999999999",
    ],
)
def test_ids_beyond_database_range_are_rejected(client, team, path):
    r = client.get(path, headers=team["owner"]["headers"])
    assert r.status_code == 422


def test_member_creates_task(client, team, task):
    assert task["status"] == "todo"
    assert task["creator"]["id"] == team["member"]["id"]
    assert task["assignee"]["id"] == team["assignee"]["id"]
    assert task["permissions"] == {"update": True, "delete": False}


def test_non_member_cannot_create_task(client, team):
    assert create_task(client, team, by="outsider").status_code == 403


def test_create_task_in_missing_project(client, team):
    r = client.post(
        "/api/projects/9999/tasks", json={"title": "Lost"}, headers=team["owner"]["headers"]
    )
    assert r.status_code == 404


def test_assignee_must_be_member(client, team):
    r = create_task(client, team, assignee_id=team["outsider"]["id"])
    assert r.status_code == 422


def test_due_date_in_past_rejected(client, team):
    r = create_task(client, team, due_date=(date.today() - timedelta(days=3)).isoformat())
    assert r.status_code == 422


def test_yesterday_allowed_for_other_time_zones(client, team):
    r = create_task(client, team, due_date=(date.today() - timedelta(days=1)).isoformat())
    assert r.status_code == 201


def test_invalid_priority_rejected(client, team):
    assert create_task(client, team, priority="urgent").status_code == 422


def test_status_cannot_be_set_on_create(client, team):
    assert create_task(client, team, status="completed").status_code == 422


def test_member_views_task(client, team, task):
    r = client.get(f"/api/tasks/{task['id']}", headers=team["owner"]["headers"])
    assert r.status_code == 200
    assert r.json()["data"]["permissions"] == {"update": False, "delete": True}


def test_outsider_cannot_view_task(client, team, task):
    r = client.get(f"/api/tasks/{task['id']}", headers=team["outsider"]["headers"])
    assert r.status_code == 403


def test_creator_updates_task(client, team, task):
    r = patch(client, team, task["id"], "member", title="Write landing page copy")
    assert r.status_code == 200
    assert r.json()["data"]["title"] == "Write landing page copy"


def test_assignee_updates_task(client, team, task):
    assert patch(client, team, task["id"], "assignee", status="in_progress").status_code == 200


def test_unrelated_member_cannot_update(client, team, task):
    assert patch(client, team, task["id"], "owner", title="Taken over").status_code == 403


def test_outsider_cannot_update(client, team, task):
    assert patch(client, team, task["id"], "outsider", title="Taken over").status_code == 403


def test_patch_keeps_fields_not_sent(client, team, task):
    data = patch(client, team, task["id"], "member", priority="low").json()["data"]
    assert data["description"] == "Hero and pricing sections"
    assert data["assignee"]["id"] == team["assignee"]["id"]


def test_patch_null_title_rejected(client, team, task):
    assert patch(client, team, task["id"], "member", title=None).status_code == 422


def test_put_replaces_task(client, team, task):
    body = {"title": "New title", "priority": "low", "status": "in_progress"}
    r = client.put(f"/api/tasks/{task['id']}", json=body, headers=team["member"]["headers"])
    data = r.json()["data"]
    assert r.status_code == 200
    assert data["description"] is None
    assert data["assignee"] is None


def test_complete_task(client, team, task):
    r = patch(client, team, task["id"], "assignee", status="completed")
    assert r.status_code == 200
    assert r.json()["data"]["completed_at"] is not None


def test_reopen_clears_completed_at(client, team, task):
    patch(client, team, task["id"], "assignee", status="completed")
    r = patch(client, team, task["id"], "assignee", status="todo")
    assert r.json()["data"]["completed_at"] is None


def test_complete_without_assignee(client, team):
    task = create_task(client, team, assignee_id=None).json()["data"]
    r = patch(client, team, task["id"], "member", status="completed")
    assert r.status_code == 422
    assert r.json()["error"]["details"] == ["Assign the task to someone first"]


def test_complete_without_description(client, team):
    task = create_task(client, team, description=None).json()["data"]
    r = patch(client, team, task["id"], "member", status="completed")
    assert r.status_code == 422
    after = client.get(f"/api/tasks/{task['id']}", headers=team["member"]["headers"]).json()
    assert after["data"]["status"] == "todo"


def test_assign_and_complete_in_one_request(client, team):
    task = create_task(client, team, assignee_id=None).json()["data"]
    r = patch(
        client, team, task["id"], "member", assignee_id=team["assignee"]["id"], status="completed"
    )
    assert r.status_code == 200


def test_owner_deletes_todo_task(client, team, task):
    r = client.delete(f"/api/tasks/{task['id']}", headers=team["owner"]["headers"])
    assert r.status_code == 204
    assert (
        client.get(f"/api/tasks/{task['id']}", headers=team["owner"]["headers"]).status_code == 404
    )


def test_owner_cannot_delete_in_progress_task(client, team, task):
    patch(client, team, task["id"], "assignee", status="in_progress")
    r = client.delete(f"/api/tasks/{task['id']}", headers=team["owner"]["headers"])
    assert r.status_code == 403


def test_creator_who_is_not_owner_cannot_delete(client, team, task):
    r = client.delete(f"/api/tasks/{task['id']}", headers=team["member"]["headers"])
    assert r.status_code == 403


def test_removed_member_open_tasks_are_unassigned(client, team, task):
    done = create_task(client, team, title="Already shipped").json()["data"]
    patch(client, team, done["id"], "assignee", status="completed")
    client.delete(
        f"/api/projects/{team['pid']}/members/{team['assignee']['id']}",
        headers=team["owner"]["headers"],
    )
    open_task = client.get(f"/api/tasks/{task['id']}", headers=team["owner"]["headers"]).json()
    closed = client.get(f"/api/tasks/{done['id']}", headers=team["owner"]["headers"]).json()
    assert open_task["data"]["assignee"] is None
    assert closed["data"]["assignee"]["id"] == team["assignee"]["id"]


@pytest.fixture
def many(client, team):
    specs = [
        ("Fix login bug", "high", None),
        ("Design pricing page", "medium", None),
        ("Write blog post", "low", None),
        ("Fix footer links", "low", None),
        ("Audit 100% coverage", "high", None),
    ]
    ids = []
    for title, priority, _ in specs:
        ids.append(create_task(client, team, title=title, priority=priority).json()["data"]["id"])
    patch(client, team, ids[0], "assignee", status="in_progress")
    return ids


def query(client, team, who="member", path="/api/tasks", **params):
    r = client.get(path, params=params, headers=team[who]["headers"])
    assert r.status_code == 200, r.text
    return r.json()


def test_search_title(client, team, many):
    titles = {t["title"] for t in query(client, team, search="fix")["data"]}
    assert titles == {"Fix login bug", "Fix footer links"}


def test_search_percent_is_literal(client, team, many):
    assert [t["title"] for t in query(client, team, search="100%")["data"]] == [
        "Audit 100% coverage"
    ]


def test_filter_status(client, team, many):
    assert [t["title"] for t in query(client, team, status="in_progress")["data"]] == [
        "Fix login bug"
    ]


def test_filter_priority(client, team, many):
    assert query(client, team, priority="low")["meta"]["total"] == 2


def test_combined_filters(client, team, many):
    r = query(client, team, search="fix", priority="low", status="todo")
    assert [t["title"] for t in r["data"]] == ["Fix footer links"]


def test_invalid_filter_value(client, team):
    r = client.get("/api/tasks?status=done", headers=team["member"]["headers"])
    assert r.status_code == 422


def test_pagination(client, team, many):
    first = query(client, team, limit=2, page=1)
    third = query(client, team, limit=2, page=3)
    beyond = query(client, team, limit=2, page=9)
    assert first["meta"] == {"page": 1, "limit": 2, "total": 5, "total_pages": 3}
    assert len(first["data"]) == 2 and len(third["data"]) == 1
    assert beyond["data"] == []
    seen = [t["id"] for p in (1, 2, 3) for t in query(client, team, limit=2, page=p)["data"]]
    assert sorted(seen) == sorted(many)


def test_limit_is_capped(client, team):
    assert client.get("/api/tasks?limit=500", headers=team["member"]["headers"]).status_code == 422


def test_sort_by_priority(client, team, many):
    priorities = [t["priority"] for t in query(client, team, sort="-priority")["data"]]
    assert priorities == ["high", "high", "medium", "low", "low"]


def test_my_tasks(client, team, many):
    assert query(client, team, who="assignee", assignee="me")["meta"]["total"] == 5
    assert query(client, team, who="member", assignee="me")["meta"]["total"] == 0


def test_outsider_search_sees_nothing(client, team, many):
    assert query(client, team, who="outsider", search="fix")["meta"]["total"] == 0


def test_project_task_list(client, team, many):
    path = f"/api/projects/{team['pid']}/tasks"
    assert query(client, team, path=path)["meta"]["total"] == 5
    r = client.get(path, headers=team["outsider"]["headers"])
    assert r.status_code == 403


def test_removed_member_cannot_edit_their_task(client, team, task):
    removed = client.delete(
        f"/api/projects/{team['pid']}/members/{team['member']['id']}",
        headers=team["owner"]["headers"],
    )
    assert removed.status_code == 204
    r = patch(client, team, task["id"], "member", title="Still mine")
    assert r.status_code == 403


def test_title_with_line_break_rejected(client, team):
    assert create_task(client, team, title="First\nSecond").status_code == 422
