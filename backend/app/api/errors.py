"""One error format everywhere: {"error": {"code": "...", "message": "..."}}.

Each custom exception (P6) is turned into the right status code here, so the
service layer never has to know about HTTP.
"""

import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.domain.exceptions import (
    AuthenticationError,
    DuplicateTicketError,
    InvalidTicketError,
    InvalidTransitionError,
    NothingToUndoError,
    PermissionDeniedError,
    QuickDeskError,
    TicketNotFoundError,
)

logger = logging.getLogger("quickdesk")

STATUS_FOR_ERROR = {
    AuthenticationError: 401,
    PermissionDeniedError: 403,
    TicketNotFoundError: 404,
    DuplicateTicketError: 409,
    InvalidTransitionError: 409,
    NothingToUndoError: 409,
    InvalidTicketError: 422,
}

CODE_FOR_STATUS = {
    400: "BAD_REQUEST",
    401: "UNAUTHORIZED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
}


def error_response(status, code, message, headers=None):
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": message}},
        headers=headers,
    )


async def quickdesk_error_handler(request: Request, error: QuickDeskError):
    status = STATUS_FOR_ERROR.get(type(error), 400)
    if status in (401, 403):
        # Security events: who tried what. No token or password is logged.
        logger.warning(
            "%s %s refused with %s: %s",
            request.method,
            request.url.path,
            status,
            error.message,
        )
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return error_response(status, error.code, error.message, headers)


def _field_name(location):
    """("body", "title") -> "title". Skips the words FastAPI adds in front."""
    names = [str(part) for part in location if part not in ("body", "query", "path")]
    return names[-1] if names else "request"


def friendly_message(problem):
    """Turn one pydantic error into a short sentence such as
    "title must be at least 5 characters"."""
    field = _field_name(problem["loc"])
    kind = problem["type"]
    context = problem.get("ctx", {})
    if kind == "string_too_short":
        return f"{field} must be at least {context['min_length']} characters"
    if kind == "string_too_long":
        return f"{field} must be at most {context['max_length']} characters"
    if kind == "missing":
        return f"{field} is required"
    if kind == "literal_error":
        return f"{field} must be one of: {context['expected']}"
    if kind in ("int_parsing", "int_type", "int_from_float"):
        return f"{field} must be a whole number"
    if kind == "greater_than":
        return f"{field} must be greater than {context['gt']}"
    if kind == "extra_forbidden":
        return f"{field} is not allowed"
    if kind == "value_error":
        return str(context.get("error", problem["msg"]))
    return f"{field}: {problem['msg']}"


async def validation_error_handler(request: Request, error: RequestValidationError):
    problems = error.errors()
    if any(problem["type"] == "json_invalid" for problem in problems):
        return error_response(400, "BAD_REQUEST", "Request body is not valid JSON")
    message = "; ".join(friendly_message(problem) for problem in problems)
    return error_response(422, "VALIDATION_ERROR", message)


async def http_error_handler(request: Request, error: StarletteHTTPException):
    code = CODE_FOR_STATUS.get(error.status_code, "HTTP_ERROR")
    message = "No such endpoint" if error.status_code == 404 else str(error.detail)
    return error_response(error.status_code, code, message)


async def unexpected_error_handler(request: Request, error: Exception):
    # The full traceback goes to the log; the user only sees a short message.
    logger.exception("Unexpected error on %s %s", request.method, request.url.path)
    return error_response(500, "INTERNAL_ERROR", "Something went wrong")


def register_error_handlers(app):
    app.add_exception_handler(QuickDeskError, quickdesk_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
