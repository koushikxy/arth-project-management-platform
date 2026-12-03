import json
import logging

from redis.exceptions import RedisError

from app.core.redis import get_redis

logger = logging.getLogger("app.cache")
DASHBOARD_TTL = 60


def dashboard_key(user_id: int) -> str:
    return f"dashboard:{user_id}"


def get_json(key: str) -> dict | None:
    redis = get_redis()
    if redis is None:
        return None
    try:
        raw = redis.get(key)
    except RedisError:
        logger.warning("Cache read failed for %s", key)
        return None
    return json.loads(raw) if raw else None


def set_json(key: str, value: dict, ttl: int) -> None:
    redis = get_redis()
    if redis is None:
        return
    try:
        redis.set(key, json.dumps(value), ex=ttl)
    except RedisError:
        logger.warning("Cache write failed for %s", key)


def forget_dashboards(user_ids) -> None:
    redis = get_redis()
    keys = [dashboard_key(uid) for uid in user_ids]
    if redis is None or not keys:
        return
    try:
        redis.delete(*keys)
    except RedisError:
        logger.warning("Cache invalidation failed")
