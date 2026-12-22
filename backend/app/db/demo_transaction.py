"""Shows a successful and a failing assign_ticket run (requirement S3, query Q9).
Run from the backend folder:  python -m app.db.demo_transaction
"""

import sqlite3

from app.db.assignments import assign_ticket
from app.db.connection import connect, create_schema, load_sample_data


def snapshot(connection, ticket_id):
    """The ticket's assignee name and how many history rows it has."""
    row = connection.execute(
        "SELECT u.name FROM tickets t LEFT JOIN users u ON u.id = t.assignee_id "
        "WHERE t.id = ?",
        (ticket_id,),
    ).fetchone()
    history = connection.execute(
        "SELECT COUNT(*) FROM ticket_history WHERE ticket_id = ?", (ticket_id,)
    ).fetchone()[0]
    return row[0], history


def main():
    connection = connect()
    create_schema(connection)
    load_sample_data(connection)

    print("SUCCESS RUN: assign ticket 3 to Kiran (user 12), done by Kiran")
    print("  before: assignee =", *snapshot(connection, 3), "(history rows)")
    assign_ticket(connection, ticket_id=3, agent_id=12, actor_id=12)
    print("  after:  assignee =", *snapshot(connection, 3), "(history rows)")

    print()
    print("FAILURE RUN: assign ticket 5 to Latha, done by user 999 (no such user)")
    print("  before: assignee =", *snapshot(connection, 5), "(history rows)")
    try:
        assign_ticket(connection, ticket_id=5, agent_id=13, actor_id=999)
    except sqlite3.IntegrityError as error:
        print("  error:", error)
    print("  after rollback: assignee =", *snapshot(connection, 5), "(history rows)")
    print("  The UPDATE was undone together with the failed INSERT.")


if __name__ == "__main__":
    main()
