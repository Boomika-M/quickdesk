"""Read the named queries from sql/queries.sql and run them (requirement S2)."""

import re

from app.db.connection import SQL_FOLDER


def load_queries():
    """Return {"Q1": "...sql...", "Q2": ...} from the queries file."""
    text = (SQL_FOLDER / "queries.sql").read_text(encoding="utf-8")
    queries = {}
    # Cut the file in front of every line that starts with "-- Qn:".
    for chunk in re.split(r"^(?=-- Q\d+:)", text, flags=re.MULTILINE):
        match = re.match(r"-- (Q\d+):", chunk)
        if match:
            queries[match.group(1)] = chunk.strip()
    return queries


def run_query(connection, name, parameters=()):
    """Run one named query. Values always go in `parameters`, never into the text."""
    return connection.execute(load_queries()[name], parameters).fetchall()
