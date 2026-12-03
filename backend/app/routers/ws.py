import asyncio
import contextlib
import json
import logging

import anyio
import jwt
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.concurrency import run_in_threadpool
from redis.asyncio import Redis as AsyncRedis

from app.authorization.engine import can
from app.core.config import get_settings
from app.core.exceptions import NotFound
from app.core.realtime import channel, hub
from app.core.security import decode_access_token
from app.db.session import SessionLocal
from app.models import User
from app.services.project_service import get_project

router = APIRouter(tags=["realtime"])
logger = logging.getLogger("app.realtime")

AUTH_TIMEOUT = 10
CLOSE_UNAUTHORIZED = 4401
CLOSE_FORBIDDEN = 4403


def check_access(token: str, project_id: int) -> tuple[int | None, int | None]:
    try:
        user_id = decode_access_token(token)
    except jwt.PyJWTError:
        return CLOSE_UNAUTHORIZED, None
    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user is None:
            return CLOSE_UNAUTHORIZED, None
        try:
            project = get_project(db, project_id)
        except NotFound:
            return CLOSE_FORBIDDEN, None
        if not can(user, "project:view", project):
            return CLOSE_FORBIDDEN, None
        return None, user.id


def removes(message: str, user_id: int) -> bool:
    event = json.loads(message)
    kind = event.get("type")
    return kind == "project.deleted" or (
        kind == "member.removed" and event.get("user_id") == user_id
    )


async def forward(websocket: WebSocket, message: str, user_id: int) -> None:
    await websocket.send_text(message)
    if removes(message, user_id):
        await websocket.close(code=CLOSE_FORBIDDEN)
        raise WebSocketDisconnect(CLOSE_FORBIDDEN)


async def forward_local(websocket: WebSocket, name: str, ready: str, user_id: int) -> None:
    queue = hub.subscribe(name)
    try:
        await websocket.send_text(ready)
        while True:
            await forward(websocket, await queue.get(), user_id)
    finally:
        hub.unsubscribe(name, queue)


async def forward_redis(
    websocket: WebSocket, name: str, ready: str, user_id: int, url: str
) -> None:
    redis = AsyncRedis.from_url(url, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe(name)
    try:
        await websocket.send_text(ready)
        async for message in pubsub.listen():
            if message["type"] == "message":
                await forward(websocket, message["data"], user_id)
    finally:
        await pubsub.unsubscribe(name)
        await redis.aclose()


async def wait_for_close(websocket: WebSocket) -> None:
    with contextlib.suppress(WebSocketDisconnect):
        while True:
            await websocket.receive_text()


@router.websocket("/ws")
async def project_events(websocket: WebSocket):
    await websocket.accept()
    try:
        first = json.loads(await asyncio.wait_for(websocket.receive_text(), AUTH_TIMEOUT))
        token, project_id = str(first["token"]), int(first["project_id"])
    except (TimeoutError, ValueError, KeyError, TypeError, WebSocketDisconnect):
        await websocket.close(code=CLOSE_UNAUTHORIZED)
        return

    refusal, user_id = await run_in_threadpool(check_access, token, project_id)
    if refusal:
        await websocket.close(code=refusal)
        return

    ready = json.dumps({"type": "ready", "project_id": project_id})
    url = get_settings().redis_url
    name = channel(project_id)
    if url:
        stream = forward_redis(websocket, name, ready, user_id, url)
    else:
        stream = forward_local(websocket, name, ready, user_id)
    try:
        async with anyio.create_task_group() as group:

            async def until_done(work) -> None:
                with contextlib.suppress(WebSocketDisconnect):
                    await work
                group.cancel_scope.cancel()

            group.start_soon(until_done, stream)
            group.start_soon(until_done, wait_for_close(websocket))
    except Exception as error:
        logger.warning("Live updates stopped: %s", error)
