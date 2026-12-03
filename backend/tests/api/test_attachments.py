from pathlib import Path

import pytest

from app.core.config import get_settings


@pytest.fixture
def team(client, make_user):
    owner, member, outsider = make_user("Asha"), make_user("Ravi"), make_user("Meera")
    pid = client.post("/api/projects", json={"name": "Launch"}, headers=owner["headers"]).json()[
        "data"
    ]["id"]
    client.post(
        f"/api/projects/{pid}/members", json={"email": member["email"]}, headers=owner["headers"]
    )
    tid = client.post(
        f"/api/projects/{pid}/tasks", json={"title": "Write copy"}, headers=owner["headers"]
    ).json()["data"]["id"]
    return {"owner": owner, "member": member, "outsider": outsider, "pid": pid, "tid": tid}


def upload(client, team, who, name="notes.txt", content=b"hello", task_id=None):
    task_id = task_id or team["tid"]
    return client.post(
        f"/api/tasks/{task_id}/attachments",
        files={"file": (name, content, "text/plain")},
        headers=team[who]["headers"],
    )


def stored_files():
    return list(Path(get_settings().upload_dir).iterdir())


def test_member_uploads_and_lists(client, team):
    r = upload(client, team, "member")
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["filename"] == "notes.txt"
    assert data["content_type"] == "text/plain"
    assert data["size"] == 5
    assert data["uploaded_by"]["id"] == team["member"]["id"]
    listed = client.get(f"/api/tasks/{team['tid']}/attachments", headers=team["owner"]["headers"])
    assert [a["id"] for a in listed.json()["data"]] == [data["id"]]


def test_download_is_forced_as_attachment(client, team):
    aid = upload(client, team, "member", "report.pdf", b"%PDF-1.4 test").json()["data"]["id"]
    r = client.get(f"/api/attachments/{aid}/download", headers=team["owner"]["headers"])
    assert r.status_code == 200
    assert r.content == b"%PDF-1.4 test"
    assert r.headers["content-type"] == "application/pdf"
    assert r.headers["content-disposition"].startswith("attachment;")
    assert r.headers["x-content-type-options"] == "nosniff"


def test_type_comes_from_extension_not_from_client(client, team):
    r = client.post(
        f"/api/tasks/{team['tid']}/attachments",
        files={"file": ("page.txt", b"<script>alert(1)</script>", "text/html")},
        headers=team["member"]["headers"],
    )
    assert r.json()["data"]["content_type"] == "text/plain"


def test_outsider_cannot_upload_list_or_download(client, team):
    aid = upload(client, team, "member").json()["data"]["id"]
    assert upload(client, team, "outsider").status_code == 403
    r = client.get(f"/api/tasks/{team['tid']}/attachments", headers=team["outsider"]["headers"])
    assert r.status_code == 403
    r = client.get(f"/api/attachments/{aid}/download", headers=team["outsider"]["headers"])
    assert r.status_code == 403


def test_blocked_file_types(client, team):
    for name in ("run.exe", "page.html", "script.svg", "noextension"):
        r = upload(client, team, "member", name)
        assert r.status_code == 422, name


def test_path_in_filename_is_stripped(client, team):
    r = upload(client, team, "member", "../../etc/passwd.txt")
    assert r.json()["data"]["filename"] == "passwd.txt"
    assert all(p.parent == Path(get_settings().upload_dir) for p in stored_files())


def test_size_limit(client, team):
    before = len(stored_files())
    r = upload(client, team, "member", "big.txt", b"x" * (1024 * 1024 + 1))
    assert r.status_code == 422
    assert len(stored_files()) == before


def test_empty_file_rejected(client, team):
    assert upload(client, team, "member", "empty.txt", b"").status_code == 422


def test_uploader_and_owner_can_delete_others_cannot(client, team, make_user):
    first = upload(client, team, "member").json()["data"]
    second = upload(client, team, "member").json()["data"]
    assert first["can_delete"] is True
    r = client.delete(f"/api/attachments/{first['id']}", headers=team["outsider"]["headers"])
    assert r.status_code == 403
    r = client.delete(f"/api/attachments/{first['id']}", headers=team["member"]["headers"])
    assert r.status_code == 204
    r = client.delete(f"/api/attachments/{second['id']}", headers=team["owner"]["headers"])
    assert r.status_code == 204


def test_other_member_cannot_delete(client, team, make_user):
    kiran = make_user("Kiran")
    client.post(
        f"/api/projects/{team['pid']}/members",
        json={"email": kiran["email"]},
        headers=team["owner"]["headers"],
    )
    aid = upload(client, team, "member").json()["data"]["id"]
    assert client.delete(f"/api/attachments/{aid}", headers=kiran["headers"]).status_code == 403


def test_deleting_task_removes_files(client, team):
    upload(client, team, "member")
    before = len(stored_files())
    client.delete(f"/api/tasks/{team['tid']}", headers=team["owner"]["headers"])
    assert len(stored_files()) == before - 1


def test_deleting_project_removes_files(client, team):
    upload(client, team, "member")
    before = len(stored_files())
    client.delete(f"/api/projects/{team['pid']}", headers=team["owner"]["headers"])
    assert len(stored_files()) == before - 1


def test_missing_attachment(client, team):
    r = client.get("/api/attachments/9999/download", headers=team["owner"]["headers"])
    assert r.status_code == 404


def test_removed_member_cannot_delete_their_file(client, team):
    aid = upload(client, team, "member").json()["data"]["id"]
    client.delete(
        f"/api/projects/{team['pid']}/members/{team['member']['id']}",
        headers=team["owner"]["headers"],
    )
    r = client.delete(f"/api/attachments/{aid}", headers=team["member"]["headers"])
    assert r.status_code == 403


def test_filename_is_cleaned():
    from app.core.storage import clean_name

    dirty = ".." + chr(92) + ".." + chr(92) + "bad;" + chr(34) + "name" + chr(13) + chr(10) + ".txt"
    assert clean_name(dirty) == "badname.txt"
    assert clean_name("../../etc/passwd") == "passwd"
    assert clean_name("") == "file"
