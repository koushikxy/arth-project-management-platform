from functools import lru_cache

from redis import Redis

from app.core.config import get_settings


@lru_cache
def get_redis() -> Redis | None:
    url = get_settings().redis_url
    return Redis.from_url(url, decode_responses=True) if url else None


@lru_cache
def get_queue_connection() -> Redis | None:
    url = get_settings().redis_url
    return Redis.from_url(url) if url else None
