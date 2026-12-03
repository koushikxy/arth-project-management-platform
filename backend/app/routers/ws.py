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


def check_access(token: str, project_id: int) -> int | None:
    try:
        user_id = decode_access_token(token)
    except jwt.PyJWTError:
        return CLOSE_UNAUTHORIZED
    with SessionLocal() as db:
        user = db.get(User, user_id)
        if user is None:
            return CLOSE_UNAUTHORIZED
        try:
            project = get_project(db, project_id)
        except NotFound:
            return CLOSE_FORBIDDEN
        return None if can(user, "project:view", project) else CLOSE_FORBIDDEN


async def forward_local(websocket: WebSocket, name: str, ready: str) -> None:
    queue = hub.subscribe(name)
    try:
        await websocket.send_text(ready)
        while True:
            await websocket.send_text(await queue.get())
    finally:
        hub.unsubscribe(name, queue)


async def forward_redis(websocket: WebSocket, name: str, ready: str, url: str) -> None:
    redis = AsyncRedis.from_url(url, decode_responses=True)
    pubsub = redis.pubsub()
    await pubsub.subscribe(name)
    try:
        await websocket.send_text(ready)
        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])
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

    refusal = await run_in_threadpool(check_access, token, project_id)
    if refusal:
        await websocket.close(code=refusal)
        return

    ready = json.dumps({"type": "ready", "project_id": project_id})
    url = get_settings().redis_url
    name = channel(project_id)
    if url:
        forward = forward_redis(websocket, name, ready, url)
    else:
        forward = forward_local(websocket, name, ready)
    try:
        async with anyio.create_task_group() as group:

            async def until_done(work) -> None:
                with contextlib.suppress(WebSocketDisconnect):
                    await work
                group.cancel_scope.cancel()

            group.start_soon(until_done, forward)
            group.start_soon(until_done, wait_for_close(websocket))
    except Exception as error:
        logger.warning("Live updates stopped: %s", error)
