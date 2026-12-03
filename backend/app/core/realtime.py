import asyncio
import json
import logging
from collections import defaultdict

from redis.exceptions import RedisError

from app.core.redis import get_redis

logger = logging.getLogger("app.realtime")


def channel(project_id: int) -> str:
    return f"project:{project_id}"


class LocalHub:
    def __init__(self):
        self.listeners: dict[str, set[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = (
            defaultdict(set)
        )

    def publish(self, name: str, message: str) -> None:
        for loop, queue in list(self.listeners[name]):
            if loop.is_closed():
                self.unsubscribe(name, queue)
                continue
            try:
                loop.call_soon_threadsafe(queue.put_nowait, message)
            except RuntimeError:
                self.unsubscribe(name, queue)

    def subscribe(self, name: str) -> asyncio.Queue:
        queue = asyncio.Queue()
        self.listeners[name].add((asyncio.get_running_loop(), queue))
        return queue

    def unsubscribe(self, name: str, queue: asyncio.Queue) -> None:
        self.listeners[name] = {item for item in self.listeners[name] if item[1] is not queue}


hub = LocalHub()


def publish(project_id: int, event: str, **data) -> None:
    message = json.dumps({"type": event, "project_id": project_id, **data})
    redis = get_redis()
    if redis is None:
        hub.publish(channel(project_id), message)
        return
    try:
        redis.publish(channel(project_id), message)
    except RedisError:
        logger.warning("Could not publish %s for project %s", event, project_id)
