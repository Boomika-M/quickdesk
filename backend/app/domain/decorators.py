"""Decorators for QuickDesk (requirement P7)."""

import functools
import logging
import time

from app.domain.exceptions import PermissionDeniedError

logger = logging.getLogger("quickdesk")


def log_call(func):
    """Log the function name and how long it took to run.
    Only the name and the time are logged. Arguments are never logged,
    because they could contain passwords or tokens.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info("%s finished in %.2f ms", func.__name__, elapsed_ms)

    return wrapper


def require_role(*allowed_roles, message=None):
    """Block the call unless the user (first argument) has an allowed role."""

    def decorator(func):
        @functools.wraps(func)
        def wrapper(user, *args, **kwargs):
            if user.role not in allowed_roles:
                text = message or (
                    f"Only {' or '.join(allowed_roles)} can use {func.__name__}"
                )
                raise PermissionDeniedError(text)
            return func(user, *args, **kwargs)

        return wrapper

    return decorator
