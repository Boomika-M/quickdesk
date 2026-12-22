"""The QuickDesk API (Stage 4).

Run from the backend folder:
    python -m app.db.setup_db
    python -m uvicorn app.main:create_app --factory --reload
Then open http://127.0.0.1:8000/docs to try every endpoint.
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.errors import register_error_handlers
from app.api.routes import router
from app.config import load_settings
from app.db.connection import connect
from app.db.setup_db import init_database
from app.domain.notifiers import FileNotifier
from app.logging_setup import configure_logging
from app.services.ticket_service import ServiceState, now_without_microseconds

logger = logging.getLogger("quickdesk")


def create_app(settings=None, notifier=None, clock=None):
    """Build the app. Tests pass their own settings, notifier and clock."""
    settings = settings or load_settings()
    configure_logging(settings.log_file)

    @asynccontextmanager
    async def lifespan(app):
        if init_database(settings.database_path):
            logger.info("Database created from the SQL files")
        connection = connect(settings.database_path)
        try:
            app.state.service.load_recent_tickets(connection)
        finally:
            connection.close()
        logger.info("QuickDesk API started")
        yield

    app = FastAPI(title="QuickDesk API", lifespan=lifespan)
    app.state.settings = settings
    app.state.service = ServiceState(
        notifier or FileNotifier(settings.notification_file),
        clock or now_without_microseconds,
    )

    # CORS: only the React app may call the API from a browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        # Only method, path, status and time. Never headers (the token is there)
        # and never the body (the password is there at login).
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info(
            "%s %s -> %s (%.1f ms)",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    register_error_handlers(app)
    app.include_router(router)
    return app
