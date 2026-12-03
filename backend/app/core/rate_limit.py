from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import get_settings
from app.core.exceptions import error_body

settings = get_settings()
limiter = Limiter(
    key_func=get_remote_address,
    enabled=settings.rate_limit_enabled,
    storage_uri=settings.redis_url or "memory://",
)


async def rate_limited(_: Request, exc: RateLimitExceeded):
    body = error_body("RATE_LIMITED", "Too many attempts, please wait a minute and try again")
    return JSONResponse(body, 429, headers={"Retry-After": "60"})
