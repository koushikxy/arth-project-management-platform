import pytest


@pytest.fixture
def owner(make_user):
    return make_user("Asha")


@pytest.fixture
def member(make_user):
    return make_user("Ravi")


@pytest.fixture
def outsider(make_user):
    return make_user("Meera")


@pytest.fixture
def project(client, owner, member):
    r = client.post(
        "/api/projects",
        json={"name": "Website relaunch", "description": "New marketing site"},
        headers=owner["headers"],
    )
    assert r.status_code == 201, r.text
    pid = r.json()["data"]["id"]
    r = client.post(
        f"/api/projects/{pid}/members", json={"email": member["email"]}, headers=owner["headers"]
    )
    assert r.status_code == 201, r.text
    return pid


def test_create_project_makes_owner_a_member(client, owner):
    r = client.post("/api/projects", json={"name": "Mobile app"}, headers=owner["headers"])
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["owner"]["id"] == owner["id"]
    assert data["member_count"] == 1
    assert data["members"][0]["is_owner"] is True
    assert data["permissions"] == {"update": True, "delete": True, "manage_members": True}


def test_create_project_validates_name(client, owner):
    r = client.post("/api/projects", json={"name": "  a "}, headers=owner["headers"])
    assert r.status_code == 422


def test_create_project_ignores_owner_from_client(client, owner, member):
    r = client.post(
        "/api/projects", json={"name": "Spoof", "owner_id": member["id"]}, headers=owner["headers"]
    )
    assert r.status_code == 422


def test_projects_require_login(client):
    assert client.get("/api/projects").status_code == 401


def test_list_shows_only_my_projects(client, project, owner, member, outsider):
    client.post("/api/projects", json={"name": "Private"}, headers=outsider["headers"])
    names = [
        p["name"] for p in client.get("/api/projects", headers=member["headers"]).json()["data"]
    ]
    assert names == ["Website relaunch"]
    other = client.get("/api/projects", headers=outsider["headers"]).json()
    assert [p["name"] for p in other["data"]] == ["Private"]
    assert other["meta"] == {"page": 1, "limit": 10, "total": 1, "total_pages": 1}


def test_list_search_and_pagination(client, owner):
    for name in ["Alpha site", "Beta app", "Gamma site"]:
        client.post("/api/projects", json={"name": name}, headers=owner["headers"])
    r = client.get("/api/projects?search=site&limit=1&page=2", headers=owner["headers"]).json()
    assert r["meta"]["total"] == 2
    assert r["meta"]["total_pages"] == 2
    assert len(r["data"]) == 1


def test_search_treats_wildcards_literally(client, owner):
    client.post("/api/projects", json={"name": "Plain name"}, headers=owner["headers"])
    r = client.get("/api/projects?search=%25", headers=owner["headers"]).json()
    assert r["meta"]["total"] == 0


def test_member_can_view_project(client, project, member):
    r = client.get(f"/api/projects/{project}", headers=member["headers"])
    assert r.status_code == 200
    assert r.json()["data"]["permissions"]["update"] is False


def test_non_member_cannot_view_project(client, project, outsider):
    r = client.get(f"/api/projects/{project}", headers=outsider["headers"])
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "PERMISSION_DENIED"


def test_missing_project_is_404(client, owner):
    assert client.get("/api/projects/9999", headers=owner["headers"]).status_code == 404


def test_owner_updates_project(client, project, owner):
    r = client.put(
        f"/api/projects/{project}",
        json={"name": "Website v2", "description": ""},
        headers=owner["headers"],
    )
    assert r.status_code == 200
    assert r.json()["data"]["name"] == "Website v2"
    assert r.json()["data"]["description"] is None


def test_member_cannot_update_project(client, project, member):
    r = client.put(f"/api/projects/{project}", json={"name": "Hijack"}, headers=member["headers"])
    assert r.status_code == 403


def test_member_cannot_delete_project(client, project, member):
    assert client.delete(f"/api/projects/{project}", headers=member["headers"]).status_code == 403


def test_owner_deletes_project_and_its_tasks(client, project, owner, member):
    client.post(
        f"/api/projects/{project}/tasks", json={"title": "Task one"}, headers=owner["headers"]
    )
    assert client.delete(f"/api/projects/{project}", headers=owner["headers"]).status_code == 204
    assert client.get(f"/api/projects/{project}", headers=owner["headers"]).status_code == 404
    assert client.get("/api/projects", headers=member["headers"]).json()["meta"]["total"] == 0


def test_list_members(client, project, member):
    r = client.get(f"/api/projects/{project}/members", headers=member["headers"])
    assert [m["user"]["name"] for m in r.json()["data"]] == ["Asha", "Ravi"]


def test_add_member_twice_conflicts(client, project, owner, member):
    r = client.post(
        f"/api/projects/{project}/members",
        json={"email": member["email"]},
        headers=owner["headers"],
    )
    assert r.status_code == 409


def test_add_unknown_email(client, project, owner):
    r = client.post(
        f"/api/projects/{project}/members",
        json={"email": "nobody@example.com"},
        headers=owner["headers"],
    )
    assert r.status_code == 404


def test_member_cannot_add_members(client, project, member, outsider):
    r = client.post(
        f"/api/projects/{project}/members",
        json={"email": outsider["email"]},
        headers=member["headers"],
    )
    assert r.status_code == 403


def test_owner_cannot_be_removed(client, project, owner):
    r = client.delete(f"/api/projects/{project}/members/{owner['id']}", headers=owner["headers"])
    assert r.status_code == 409


def test_remove_member(client, project, owner, member):
    r = client.delete(f"/api/projects/{project}/members/{member['id']}", headers=owner["headers"])
    assert r.status_code == 204
    assert client.get(f"/api/projects/{project}", headers=member["headers"]).status_code == 403


def test_remove_non_member(client, project, owner, outsider):
    r = client.delete(f"/api/projects/{project}/members/{outsider['id']}", headers=owner["headers"])
    assert r.status_code == 404
