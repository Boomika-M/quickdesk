"""Create the database file for the API from the SQL files.

Run from the backend folder:
    python -m app.db.setup_db           create it if it does not exist yet
    python -m app.db.setup_db --reset   delete it and start again from the sample data
"""

import sys
from pathlib import Path

from app.config import load_settings
from app.db.connection import connect, create_schema, load_sample_data
from app.db.query_plan import create_index


def has_tables(connection):
    row = connection.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'tickets'"
    ).fetchone()
    return row[0] == 1


def init_database(database_path, reset=False):
    """Build schema, index and sample data. Returns True if it was built now."""
    path = Path(database_path)
    if reset and path.exists():
        path.unlink()
    connection = connect(database_path)
    try:
        if has_tables(connection):
            return False
        create_schema(connection)
        create_index(connection)
        load_sample_data(connection)
        return True
    finally:
        connection.close()


if __name__ == "__main__":
    settings = load_settings()
    built = init_database(settings.database_path, reset="--reset" in sys.argv)
    if built:
        print(f"Created {settings.database_path} with the sample data.")
    else:
        print(f"{settings.database_path} already exists. Use --reset to rebuild it.")
