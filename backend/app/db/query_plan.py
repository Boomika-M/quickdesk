"""Creating the index and reading query plans (requirement S4, query Q10)."""

from app.db.connection import run_sql_file

# The query the index is meant to speed up: find tickets by status and priority.
FIND_SQL = "SELECT id, title FROM tickets WHERE status = ? AND priority = ?"
PLAN_SQL = (
    "EXPLAIN QUERY PLAN SELECT id, title FROM tickets WHERE status = ? AND priority = ?"
)


def create_index(connection):
    run_sql_file(connection, "index.sql")


def plan_for(connection, status, priority):
    """How SQLite will run the query, as a list of plain sentences."""
    rows = connection.execute(PLAN_SQL, (status, priority)).fetchall()
    return [row["detail"] for row in rows]


def find_tickets(connection, status, priority):
    return connection.execute(FIND_SQL, (status, priority)).fetchall()
