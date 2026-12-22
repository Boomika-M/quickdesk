"""Reading users, tickets, history and categories from the database (requirement S5).

Every query uses ? placeholders. No SQL is ever built from text a user typed.
"""

from datetime import datetime

from app.domain.streaming import stream_tickets
from app.domain.tickets import Ticket
from app.domain.users import Admin, Agent, Employee
from app.dsa.audit_trail import AuditEvent, AuditTrail
from app.dsa.category_tree import build_category_tree
from app.dsa.ticket_queue import TicketQueue

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
ROLE_CLASSES = {"employee": Employee, "agent": Agent, "admin": Admin}


def parse_time(text):
    return None if text is None else datetime.strptime(text, TIME_FORMAT)


# ---------- users ----------


def row_to_user(row):
    if row is None:
        return None
    user_class = ROLE_CLASSES[row["role"]]
    return user_class(row["id"], row["name"], row["email"], row["password_hash"])


def get_user(connection, user_id):
    row = connection.execute(
        "SELECT id, name, email, password_hash, role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return row_to_user(row)


def get_user_by_email(connection, email):
    row = connection.execute(
        "SELECT id, name, email, password_hash, role FROM users "
        "WHERE lower(email) = lower(?)",
        (email,),
    ).fetchone()
    return row_to_user(row)


# ---------- tickets ----------


def row_to_ticket(row):
    return Ticket(
        ticket_id=row["id"],
        title=row["title"],
        description=row["description"],
        category_id=row["category_id"],
        priority=row["priority"],
        requester_id=row["requester_id"],
        assignee_id=row["assignee_id"],
        status=row["status"],
        created_at=parse_time(row["created_at"]),
        resolved_at=parse_time(row["resolved_at"]),
    )


def get_ticket(connection, ticket_id):
    row = connection.execute(
        "SELECT id, title, description, category_id, priority, status, requester_id, "
        "assignee_id, created_at, resolved_at FROM tickets WHERE id = ?",
        (ticket_id,),
    ).fetchone()
    return None if row is None else row_to_ticket(row)


# The list query is made of fixed text that we wrote. Each filter is written as
# "(? IS NULL OR column = ?)", so an empty filter simply matches everything.
_LIST_START = (
    "SELECT id, title, description, category_id, priority, status, requester_id, "
    "assignee_id, created_at, resolved_at FROM tickets "
    "WHERE (? IS NULL OR status = ?) "
    "AND (? IS NULL OR priority = ?) "
    "AND (? IS NULL OR requester_id = ?) "
    "AND (? IS NULL OR title LIKE ? ESCAPE '\\') "
)

# ORDER BY cannot take a ? placeholder, so the sort is chosen from this fixed list.
# Anything that is not a key here is refused, which blocks injection through "sort".
_ORDER_BY = {
    "newest": "ORDER BY created_at DESC, id DESC",
    "oldest": "ORDER BY created_at ASC, id ASC",
    "priority": (
        "ORDER BY CASE priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 "
        "WHEN 'Medium' THEN 3 ELSE 4 END, created_at, id"
    ),
}
LIST_QUERIES = {name: _LIST_START + order for name, order in _ORDER_BY.items()}


def _like_pattern(search):
    """Turn the typed text into a LIKE pattern, treating % and _ as plain letters."""
    if not search:
        return None
    escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def list_tickets(
    connection,
    status=None,
    priority=None,
    search=None,
    requester_id=None,
    sort="newest",
):
    if sort not in LIST_QUERIES:
        raise ValueError(f"Unknown sort: {sort}")
    pattern = _like_pattern(search)
    parameters = (
        status,
        status,
        priority,
        priority,
        requester_id,
        requester_id,
        pattern,
        pattern,
    )
    rows = connection.execute(LIST_QUERIES[sort], parameters).fetchall()
    return [row_to_ticket(row) for row in rows]


# ---------- connecting the Stage 1 and 2 code to the database ----------


def fetch_ticket_batch(connection, limit, offset):
    """One page of tickets, oldest id first (the fetch_batch that P8 needs)."""
    rows = connection.execute(
        "SELECT id, title, description, category_id, priority, status, requester_id, "
        "assignee_id, created_at, resolved_at FROM tickets "
        "ORDER BY id LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    return [row_to_ticket(row) for row in rows]


def stream_all_tickets(connection, batch_size):
    """P8: yield the tickets from the database one batch at a time."""

    def fetch_batch(limit, offset):
        return fetch_ticket_batch(connection, limit, offset)

    return stream_tickets(batch_size, fetch_batch)


def load_queue(connection):
    """D1: the agent queue, built from the database, oldest ticket first."""
    rows = connection.execute(
        "SELECT id, title, description, category_id, priority, status, requester_id, "
        "assignee_id, created_at, resolved_at FROM tickets "
        "WHERE status IN ('Open', 'InProgress') ORDER BY created_at, id"
    ).fetchall()
    return TicketQueue.from_tickets([row_to_ticket(row) for row in rows])


def load_audit_trail(connection, ticket_id):
    """D5: the ticket's history as a linked list, oldest event first."""
    rows = connection.execute(
        "SELECT h.event, h.old_value, h.new_value, h.created_at, h.actor_id, "
        "actor.name AS actor_name, assignee.name AS assignee_name "
        "FROM ticket_history h "
        "JOIN users actor ON actor.id = h.actor_id "
        "LEFT JOIN users assignee "
        "ON h.event = 'assigned' AND assignee.id = CAST(h.new_value AS INTEGER) "
        "WHERE h.ticket_id = ? ORDER BY h.created_at, h.id",
        (ticket_id,),
    ).fetchall()
    return AuditTrail.from_events([_history_event(row) for row in rows])


def _history_event(row):
    if row["event"] == "created":
        text = f"Created by {row['actor_name']}"
    elif row["event"] == "assigned":
        text = f"Assigned to {row['assignee_name']}"
    elif row["event"] == "unassigned":
        text = "Unassigned"
    else:
        text = f"Status {row['old_value']} to {row['new_value']}"
    return AuditEvent(text, row["actor_id"], parse_time(row["created_at"]))


def load_category_tree(connection):
    """D8: the category tree, built from the database rows."""
    rows = connection.execute(
        "SELECT id, name, parent_id FROM categories ORDER BY id"
    ).fetchall()
    return build_category_tree([(r["id"], r["name"], r["parent_id"]) for r in rows])


# ---------- extra reads for the API ----------


def list_comments(connection, ticket_id):
    """Comments of one ticket with the author's name, oldest first."""
    rows = connection.execute(
        "SELECT c.id, c.body, c.created_at, c.author_id, u.name AS author_name "
        "FROM ticket_comments c JOIN users u ON u.id = c.author_id "
        "WHERE c.ticket_id = ? ORDER BY c.created_at, c.id",
        (ticket_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def user_names(connection):
    """{user id: name}, so ticket lists can show names without one query per row."""
    rows = connection.execute("SELECT id, name FROM users").fetchall()
    return {row["id"]: row["name"] for row in rows}


def category_names(connection):
    rows = connection.execute("SELECT id, name FROM categories").fetchall()
    return {row["id"]: row["name"] for row in rows}


def list_agents(connection):
    """Agents that tickets can be assigned to (for the agent dashboard)."""
    rows = connection.execute(
        "SELECT id, name FROM users WHERE role = 'agent' ORDER BY name"
    ).fetchall()
    return [dict(row) for row in rows]


def recent_tickets(connection, since):
    """Tickets created after `since`, used to fill the duplicate detector (D3)."""
    rows = connection.execute(
        "SELECT id, title, requester_id, created_at FROM tickets "
        "WHERE created_at >= ? ORDER BY created_at",
        (since.strftime(TIME_FORMAT),),
    ).fetchall()
    return [
        (row["id"], row["title"], row["requester_id"], parse_time(row["created_at"]))
        for row in rows
    ]
