"""Saving changes to the database (requirements S3 and S5).

Every change that touches more than one row runs inside transaction(), so the
ticket and its history row are saved together or not at all.
All values go in ? placeholders.
"""

from contextlib import contextmanager

from app.domain.exceptions import InvalidTicketError

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def _text(when):
    return None if when is None else when.strftime(TIME_FORMAT)


@contextmanager
def transaction(connection):
    """BEGIN, then COMMIT if the block worked, or ROLLBACK on any error."""
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield connection
    except Exception:
        connection.rollback()
        raise
    connection.commit()


def _add_history(connection, ticket_id, actor_id, event, old, new, when):
    connection.execute(
        "INSERT INTO ticket_history "
        "(ticket_id, actor_id, event, old_value, new_value, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (ticket_id, actor_id, event, old, new, _text(when)),
    )


def insert_ticket(
    connection, title, description, category_id, priority, requester_id, created_at
):
    """Save a new Open ticket and its 'created' history row. Returns the new id."""
    with transaction(connection):
        category = connection.execute(
            "SELECT id FROM categories WHERE id = ?", (category_id,)
        ).fetchone()
        if category is None:
            raise InvalidTicketError(f"category_id {category_id} does not exist")
        cursor = connection.execute(
            "INSERT INTO tickets (title, description, category_id, priority, status, "
            "requester_id, created_at) VALUES (?, ?, ?, ?, 'Open', ?, ?)",
            (
                title,
                description,
                category_id,
                priority,
                requester_id,
                _text(created_at),
            ),
        )
        ticket_id = cursor.lastrowid
        _add_history(
            connection, ticket_id, requester_id, "created", None, None, created_at
        )
    return ticket_id


def update_status(
    connection, ticket_id, actor_id, old_status, new_status, resolved_at, when
):
    """Save a status change and its history row together."""
    with transaction(connection):
        connection.execute(
            "UPDATE tickets SET status = ?, resolved_at = ? WHERE id = ?",
            (new_status, _text(resolved_at), ticket_id),
        )
        _add_history(
            connection, ticket_id, actor_id, "status", old_status, new_status, when
        )


def set_assignee(connection, ticket_id, assignee_id, actor_id, when):
    """Put back an earlier assignee (used by undo). None means nobody."""
    with transaction(connection):
        connection.execute(
            "UPDATE tickets SET assignee_id = ? WHERE id = ?", (assignee_id, ticket_id)
        )
        if assignee_id is None:
            _add_history(
                connection, ticket_id, actor_id, "unassigned", None, None, when
            )
        else:
            _add_history(
                connection,
                ticket_id,
                actor_id,
                "assigned",
                None,
                str(assignee_id),
                when,
            )


def insert_comment(connection, ticket_id, author_id, body, created_at):
    with transaction(connection):
        cursor = connection.execute(
            "INSERT INTO ticket_comments (ticket_id, author_id, body, created_at) "
            "VALUES (?, ?, ?, ?)",
            (ticket_id, author_id, body, _text(created_at)),
        )
    return cursor.lastrowid


def insert_category(connection, name, parent_id=None):
    """Add a category. parent_id None makes it a top-level category."""
    with transaction(connection):
        if parent_id is not None:
            parent = connection.execute(
                "SELECT id FROM categories WHERE id = ?", (parent_id,)
            ).fetchone()
            if parent is None:
                raise InvalidTicketError(f"parent_id {parent_id} does not exist")
        taken = connection.execute(
            "SELECT id FROM categories WHERE lower(name) = lower(?)", (name,)
        ).fetchone()
        if taken is not None:
            raise InvalidTicketError(f"Category {name} already exists")
        cursor = connection.execute(
            "INSERT INTO categories (name, parent_id) VALUES (?, ?)", (name, parent_id)
        )
    return cursor.lastrowid
