import fakeredis
import pytest

from app.core import redis as redis_module
from app.services import cache


@pytest.fixture
def fake_redis(monkeypatch):
    server = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(cache, "get_redis", lambda: server)
    return server


def stats(client, user):
    return client.get("/api/dashboard/stats", headers=user["headers"]).json()["data"]["stats"]


def test_dashboard_is_cached_per_user(client, make_user, fake_redis):
    user = make_user()
    stats(client, user)
    assert fake_redis.exists(f"dashboard:{user['id']}")
    assert 0 < fake_redis.ttl(f"dashboard:{user['id']}") <= cache.DASHBOARD_TTL


def test_changes_clear_the_cache_for_every_member(client, make_user, fake_redis):
    owner, member = make_user("Asha"), make_user("Ravi")
    pid = client.post("/api/projects", json={"name": "Launch"}, headers=owner["headers"]).json()[
        "data"
    ]["id"]
    client.post(
        f"/api/projects/{pid}/members", json={"email": member["email"]}, headers=owner["headers"]
    )
    assert stats(client, member)["total_tasks"] == 0
    client.post(f"/api/projects/{pid}/tasks", json={"title": "New one"}, headers=owner["headers"])
    assert stats(client, member)["total_tasks"] == 1


def test_removed_member_stops_seeing_counts(client, make_user, fake_redis):
    owner, member = make_user("Asha"), make_user("Ravi")
    pid = client.post("/api/projects", json={"name": "Launch"}, headers=owner["headers"]).json()[
        "data"
    ]["id"]
    client.post(
        f"/api/projects/{pid}/members", json={"email": member["email"]}, headers=owner["headers"]
    )
    assert stats(client, member)["total_projects"] == 1
    client.delete(f"/api/projects/{pid}/members/{member['id']}", headers=owner["headers"])
    assert stats(client, member)["total_projects"] == 0


def test_app_works_when_redis_is_down(client, make_user, monkeypatch):
    broken = fakeredis.FakeRedis(decode_responses=True)
    broken.connected = False
    monkeypatch.setattr(cache, "get_redis", lambda: broken)
    user = make_user()
    assert client.get("/api/dashboard/stats", headers=user["headers"]).status_code == 200


def test_no_redis_means_no_cache():
    redis_module.get_redis.cache_clear()
    assert redis_module.get_redis() is None
