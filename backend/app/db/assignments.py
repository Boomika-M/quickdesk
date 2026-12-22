"""Assigning a ticket to an agent as one database transaction (requirement S3)."""

from datetime import datetime

from app.domain.exceptions import InvalidTicketError

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


def assign_ticket(connection, ticket_id, agent_id, actor_id, when=None):
    """Give a ticket to an agent and write a history row, all or nothing.

    Both changes are inside one transaction: COMMIT if everything worked,
    ROLLBACK on any error, so the database is never left half-updated.
    Returns the id of the new history row.
    """
    if connection.in_transaction:
        raise RuntimeError("assign_ticket needs a connection with no open transaction")
    when_text = (when or datetime.now()).strftime(TIME_FORMAT)

    try:
        connection.execute("BEGIN IMMEDIATE")  # start the transaction, lock for writing

        ticket = connection.execute(
            "SELECT assignee_id FROM tickets WHERE id = ?", (ticket_id,)
        ).fetchone()
        if ticket is None:
            raise InvalidTicketError(f"Ticket {ticket_id} not found")

        agent = connection.execute(
            "SELECT role FROM users WHERE id = ?", (agent_id,)
        ).fetchone()
        if agent is None or agent["role"] != "agent":
            raise InvalidTicketError(f"User {agent_id} is not an agent")

        old_assignee = ticket["assignee_id"]

        # Step 1: change the ticket.
        connection.execute(
            "UPDATE tickets SET assignee_id = ? WHERE id = ?", (agent_id, ticket_id)
        )
        # Step 2: write the history row. If this fails (for example the actor does
        # not exist), the database refuses it and step 1 is undone by the rollback.
        cursor = connection.execute(
            "INSERT INTO ticket_history "
            "(ticket_id, actor_id, event, old_value, new_value, created_at) "
            "VALUES (?, ?, 'assigned', ?, ?, ?)",
            (
                ticket_id,
                actor_id,
                None if old_assignee is None else str(old_assignee),
                str(agent_id),
                when_text,
            ),
        )
        connection.commit()
        return cursor.lastrowid
    except Exception:
        connection.rollback()
        raise
