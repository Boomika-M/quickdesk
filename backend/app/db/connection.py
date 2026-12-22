"""Opening the SQLite database and building it from the SQL files (S1, S5)."""

import sqlite3
from pathlib import Path

# backend/sql, next to the app folder
SQL_FOLDER = Path(__file__).resolve().parents[2] / "sql"


def connect(database_path=":memory:", same_thread=True):
    """Open a database. Use ':memory:' for a throw-away one (tests).

    The API opens one connection per request, but FastAPI may run the request
    on a different worker thread than the one that opened it, so the API
    passes same_thread=False. The connection is still used by one request only.
    """
    connection = sqlite3.connect(database_path, check_same_thread=same_thread)
    connection.row_factory = sqlite3.Row  # read columns by name: row["title"]
    # SQLite ignores foreign keys unless this is switched on for each connection.
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def run_sql_file(connection, file_name):
    script = (SQL_FOLDER / file_name).read_text(encoding="utf-8")
    connection.executescript(script)


def create_schema(connection):
    run_sql_file(connection, "schema.sql")


def load_sample_data(connection):
    run_sql_file(connection, "sample_data.sql")


if __name__ == "__main__":
    demo = connect()
    create_schema(demo)
    tables = demo.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name"
    ).fetchall()
    for table in tables:
        print(table["name"])
        columns = demo.execute(
            'SELECT name, type, "notnull", pk FROM pragma_table_info(?)',
            (table["name"],),
        )
        for column in columns:
            flags = []
            if column["pk"]:
                flags.append("primary key")
            if column["notnull"]:
                flags.append("not null")
            print(f"    {column['name']:<14}{column['type']:<9}{' '.join(flags)}")
