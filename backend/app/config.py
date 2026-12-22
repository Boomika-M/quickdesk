"""Settings for the API, read from the .env file or the environment.

The real .env is never committed. .env.example shows the names with fake values.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# quickdesk/.env, at the project root (two folders above backend/app)
PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    secret_key: str
    database_path: str
    frontend_origin: str
    token_hours: int = 8
    log_file: str = "quickdesk.log"
    notification_file: str = "notifications.log"


def load_settings():
    """Build the settings. Values already in the environment win over .env."""
    load_dotenv(PROJECT_ROOT / ".env")
    secret_key = os.environ.get("SECRET_KEY", "")
    if len(secret_key) < 16:
        raise RuntimeError(
            "SECRET_KEY is missing or shorter than 16 characters. "
            "Copy .env.example to .env and put a long random value in it."
        )
    return Settings(
        secret_key=secret_key,
        database_path=os.environ.get("DATABASE_PATH", "quickdesk.db"),
        frontend_origin=os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173"),
        token_hours=int(os.environ.get("TOKEN_HOURS", "8")),
        log_file=os.environ.get("LOG_FILE", "quickdesk.log"),
        notification_file=os.environ.get("NOTIFICATION_FILE", "notifications.log"),
    )
