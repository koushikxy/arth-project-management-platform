import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.errors")


class AppError(Exception):
    status_code = 400
    code = "BAD_REQUEST"

    def __init__(self, message: str, details: list | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or []


class NotFound(AppError):
    status_code = 404
    code = "NOT_FOUND"


class Conflict(AppError):
    status_code = 409
    code = "CONFLICT"


class Unauthorized(AppError):
    status_code = 401
    code = "UNAUTHORIZED"


class PermissionDenied(AppError):
    status_code = 403
    code = "PERMISSION_DENIED"


class BusinessRuleError(AppError):
    status_code = 422
    code = "BUSINESS_RULE_VIOLATION"


def error_body(code: str, message: str, details: list | None = None) -> dict:
    return {"success": False, "error": {"code": code, "message": message, "details": details or []}}


def field_error(err: dict) -> dict:
    if err["type"] == "json_invalid":
        return {"field": "body", "message": "Request body is not valid JSON"}
    field = ".".join(str(p) for p in err["loc"][1:]) or str(err["loc"][0])
    return {"field": field, "message": err["msg"].removeprefix("Value error, ")}


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error(_: Request, exc: AppError):
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        body = error_body(exc.code, exc.message, exc.details)
        return JSONResponse(body, exc.status_code, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError):
        details = [field_error(err) for err in exc.errors()]
        body = error_body("VALIDATION_ERROR", "Some fields are missing or invalid", details)
        return JSONResponse(body, 422)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(_: Request, exc: StarletteHTTPException):
        codes = {404: "NOT_FOUND", 405: "METHOD_NOT_ALLOWED"}
        body = error_body(codes.get(exc.status_code, "HTTP_ERROR"), str(exc.detail))
        return JSONResponse(body, exc.status_code, headers=getattr(exc, "headers", None))

    @app.exception_handler(IntegrityError)
    async def integrity_error(_: Request, exc: IntegrityError):
        logger.warning("Integrity error: %s", exc.orig)
        return JSONResponse(error_body("CONFLICT", "This change conflicts with existing data"), 409)

    @app.exception_handler(Exception)
    async def unexpected_error(_: Request, exc: Exception):
        logger.exception("Unhandled error")
        return JSONResponse(error_body("INTERNAL_ERROR", "Something went wrong on our side"), 500)
