from fastapi import APIRouter
from fastapi.testclient import TestClient

from app.main import create_app


def assert_error_shape(body, code):
    assert body["success"] is False
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)
    assert isinstance(body["error"]["details"], list)


def test_unknown_route(client):
    r = client.get("/api/nothing-here")
    assert r.status_code == 404
    assert_error_shape(r.json(), "NOT_FOUND")


def test_wrong_method(client):
    r = client.delete("/api/auth/me")
    assert r.status_code == 405
    assert_error_shape(r.json(), "METHOD_NOT_ALLOWED")


def test_malformed_json(client):
    r = client.post(
        "/api/auth/login", content="{not json", headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 422
    assert_error_shape(r.json(), "VALIDATION_ERROR")
    assert r.json()["error"]["details"][0]["field"] == "body"


def test_validation_details_name_the_field(client):
    r = client.post("/api/auth/register", json={"name": "", "email": "x", "password": "y"})
    fields = {d["field"] for d in r.json()["error"]["details"]}
    assert fields == {"name", "email", "password"}


def test_bad_path_param(client, make_user):
    user = make_user()
    r = client.get("/api/projects/abc", headers=user["headers"])
    assert r.status_code == 422
    assert_error_shape(r.json(), "VALIDATION_ERROR")
    assert r.json()["error"]["details"][0]["field"] == "project_id"


def test_unexpected_error_hides_internals():
    app = create_app()
    router = APIRouter()

    @router.get("/api/boom")
    def boom():
        raise RuntimeError("database password is hunter2")

    app.include_router(router)
    r = TestClient(app, raise_server_exceptions=False).get("/api/boom")
    assert r.status_code == 500
    assert_error_shape(r.json(), "INTERNAL_ERROR")
    assert "hunter2" not in r.text


def test_every_response_has_request_id(client):
    r = client.get("/api/health")
    assert len(r.headers["x-request-id"]) == 32
    r = client.get("/api/health", headers={"X-Request-ID": "abc123"})
    assert r.headers["x-request-id"] == "abc123"
    r = client.get("/api/health", headers={"X-Request-ID": "bad id\n"})
    assert r.headers["x-request-id"] != "bad id\n"


def test_success_shape(client, make_user):
    user = make_user()
    body = client.get("/api/auth/me", headers=user["headers"]).json()
    assert body["success"] is True
    assert set(body) == {"success", "message", "data"}


def test_api_responses_are_not_cached(client, make_user):
    user = make_user()
    r = client.get("/api/auth/me", headers=user["headers"])
    assert r.headers["cache-control"] == "no-store"
