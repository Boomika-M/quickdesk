"""Service layer: the business rules between the API and the database.

The API calls these functions. They use the domain classes (Stage 1), the data
structures (Stage 2) and the database code (Stage 3). They raise the custom
exceptions (P6); the API turns each one into a status code.
The first argument is always the logged-in user, so @require_role (P7) can check it.
"""

import logging
from datetime import datetime

from app.db import repository, writes
from app.db.assignments import assign_ticket
from app.db.queries import run_query
from app.domain.decorators import log_call, require_role
from app.domain.exceptions import (
    AuthenticationError,
    NothingToUndoError,
    PermissionDeniedError,
    TicketNotFoundError,
)
from app.domain.users import waste_password_check
from app.dsa.category_tree import tree_to_dicts
from app.dsa.duplicate_detector import WINDOW, DuplicateDetector
from app.dsa.frequency import count_by_category
from app.dsa.ticket_queue import TicketQueue
from app.dsa.undo_stack import (
    STATUS_CHANGE,
    UndoStack,
    record_assignment,
    record_status_change,
    undo_last,
)

logger = logging.getLogger("quickdesk")


def now_without_microseconds():
    return datetime.now().replace(microsecond=0)


class ServiceState:
    """What the service keeps in memory between requests."""

    def __init__(self, notifier, clock=now_without_microseconds):
        self.notifier = notifier  # any Notifier (P5): console, file or a test one
        self.clock = clock
        self.duplicates = DuplicateDetector()  # D3
        self.undo_stacks = {}  # agent id -> UndoStack (D2)

    def stack_for(self, user_id):
        if user_id not in self.undo_stacks:
            self.undo_stacks[user_id] = UndoStack()
        return self.undo_stacks[user_id]

    def load_recent_tickets(self, connection):
        """Fill the duplicate detector with the last 24 hours, after a restart."""
        now = self.clock()
        for ticket_id, title, requester_id, created_at in repository.recent_tickets(
            connection, now - WINDOW
        ):
            self.duplicates.register(requester_id, title, ticket_id, created_at)


# ---------- helpers ----------


def _load_ticket(connection, ticket_id):
    ticket = repository.get_ticket(connection, ticket_id)
    if ticket is None:
        raise TicketNotFoundError(f"Ticket {ticket_id} not found")
    return ticket


def _check_can_see(user, ticket):
    """Employees may only open their own tickets. Agents and admins see all."""
    if not user.can_do("view_all_tickets") and ticket.requester_id != user.id:
        raise PermissionDeniedError("You can only see your own tickets")


def _notify_requester(connection, state, ticket, message):
    """Tell the requester. A failed notification must not undo the change."""
    requester = repository.get_user(connection, ticket.requester_id)
    try:
        state.notifier.send(requester, message)  # called through the base type
    except OSError as error:
        logger.error("Notification for ticket %s failed: %s", ticket.id, error)


# ---------- login ----------


@log_call
def login(connection, email, password):
    """Return the user for a correct email and password."""
    user = repository.get_user_by_email(connection, email)
    if user is None:
        # Same bcrypt work as a wrong password, so timing does not reveal
        # whether the email exists.
        waste_password_check(password)
    if user is None or not user.check_password(password):
        # Security event. The password is never written to the log.
        logger.warning("Failed login for email %s", email)
        raise AuthenticationError("Wrong email or password")
    logger.info("User %s logged in", user.id)
    return user


# ---------- tickets ----------


@log_call
def list_tickets(
    user, connection, status=None, priority=None, search=None, sort="newest"
):
    # Polymorphism (P2): the same can_do() call answers differently per role.
    requester_id = None if user.can_do("view_all_tickets") else user.id
    return repository.list_tickets(
        connection,
        status=status,
        priority=priority,
        search=search,
        requester_id=requester_id,
        sort=sort,
    )


@log_call
def create_ticket(user, connection, state, title, description, category_id, priority):
    if not user.can_do("create_ticket"):
        raise PermissionDeniedError("Only employees can raise tickets")
    now = state.clock()
    state.duplicates.check(user.id, title, now)  # raises DuplicateTicketError (D3)
    ticket_id = writes.insert_ticket(
        connection, title.strip(), description, category_id, priority, user.id, now
    )
    state.duplicates.register(user.id, title, ticket_id, now)
    logger.info("Ticket %s created by user %s", ticket_id, user.id)
    return repository.get_ticket(connection, ticket_id)


@log_call
def get_ticket_detail(user, connection, ticket_id):
    ticket = _load_ticket(connection, ticket_id)
    _check_can_see(user, ticket)
    return ticket, repository.list_comments(connection, ticket_id)


@log_call
def add_comment(user, connection, state, ticket_id, body):
    ticket = _load_ticket(connection, ticket_id)
    _check_can_see(user, ticket)
    comment_id = writes.insert_comment(
        connection, ticket_id, user.id, body.strip(), state.clock()
    )
    comments = repository.list_comments(connection, ticket_id)
    return next(comment for comment in comments if comment["id"] == comment_id)


@log_call
def ticket_history(user, connection, ticket_id):
    """The timeline, read from the linked-list audit trail (D5)."""
    ticket = _load_ticket(connection, ticket_id)
    _check_can_see(user, ticket)
    return repository.load_audit_trail(connection, ticket_id)


@log_call
@require_role("agent", "admin", message="Only agents can change status")
def update_ticket(user, connection, state, ticket_id, status=None, assignee_id=None):
    """Assign and/or change status. Each change is saved in its own transaction
    and pushed on the agent's undo stack."""
    ticket = _load_ticket(connection, ticket_id)
    stack = state.stack_for(user.id)
    now = state.clock()

    # Check the status move first. Otherwise a request with an assignee and a
    # not-allowed status would save the assignment and then answer 409.
    if status is not None:
        ticket.check_transition(status)

    if assignee_id is not None and assignee_id != ticket.assignee_id:
        assign_ticket(connection, ticket.id, assignee_id, user.id, now)  # S3
        record_assignment(stack, ticket, assignee_id)

    if status is not None:
        old_status, old_resolved_at = ticket.status, ticket.resolved_at
        # Checks the allowed moves (P4), raising InvalidTransitionError before
        # anything is saved, and remembers the action for undo (D2).
        record_status_change(stack, ticket, status, now)
        try:
            writes.update_status(
                connection,
                ticket.id,
                user.id,
                old_status,
                status,
                ticket.resolved_at,
                now,
            )
        except Exception:
            # The database refused, so forget the action: there is nothing to undo.
            stack.pop()
            ticket.restore_status(old_status, old_resolved_at)
            logger.error("Saving status of ticket %s failed", ticket.id)
            raise
        _notify_requester(
            connection, state, ticket, f"Ticket {ticket.id} is now {ticket.status}"
        )

    return repository.get_ticket(connection, ticket.id)


# ---------- agent area ----------


@log_call
@require_role("agent", "admin", message="Only agents can use the queue")
def next_ticket(user, connection):
    """The next Open ticket: oldest one of the highest priority (D1).
    Returns (ticket or None, how many are waiting per priority)."""
    waiting = repository.list_tickets(connection, status="Open", sort="oldest")
    queue = TicketQueue.from_tickets(waiting)
    return queue.peek(), queue.size_by_priority()


@log_call
@require_role("agent", "admin", message="Only agents can undo")
def undo(user, connection, state):
    """Reverse the agent's most recent action, in memory and in the database."""
    stack = state.stack_for(user.id)
    action = stack.peek()
    if action is None:
        raise NothingToUndoError("Nothing to undo")

    ticket = _load_ticket(connection, action.ticket_id)
    now = state.clock()
    try:
        undo_last(stack, {ticket.id: ticket})  # changes the ticket and pops (D2)
        if action.kind == STATUS_CHANGE:
            writes.update_status(
                connection,
                ticket.id,
                user.id,
                action.new_value,
                action.old_value,
                ticket.resolved_at,
                now,
            )
        else:
            writes.set_assignee(connection, ticket.id, action.old_value, user.id, now)
    except Exception:
        # The database refused, so keep the action on the stack for another try.
        if stack.peek() is not action:
            stack.push(action)
        logger.error("Undo of %s failed", action.describe())
        raise
    finally:
        logger.info("Undo requested by user %s", user.id)
    return action, repository.get_ticket(connection, ticket.id)


def undo_history(user, state):
    """The actions the agent can still undo, oldest first."""
    return state.stack_for(user.id).items()


# ---------- categories and reports ----------


def category_tree(connection):
    return tree_to_dicts(repository.load_category_tree(connection))  # D8


@log_call
@require_role("admin", message="Only admins can manage categories")
def add_category(user, connection, name, parent_id=None):
    category_id = writes.insert_category(connection, name.strip(), parent_id)
    logger.info("Category %s added by user %s", category_id, user.id)
    return category_id


@log_call
@require_role("admin", message="Only admins can view reports")
def report_summary(user, connection):
    """Counts, average resolution time and workload (queries Q2, Q3 and Q5)."""
    # P8: read the tickets in batches with the generator, then count them in
    # one pass with a dictionary (D4).
    tickets = [
        ticket
        for batch in repository.stream_all_tickets(connection, batch_size=100)
        for ticket in batch
    ]
    names = repository.category_names(connection)
    per_category = {
        names[category_id]: count
        for category_id, count in count_by_category(tickets).items()
    }
    return {
        "total_tickets": len(tickets),
        "by_status": {
            row["status"]: row["ticket_count"] for row in run_query(connection, "Q2")
        },
        "avg_resolution_hours": {
            row["category"]: row["avg_hours"] for row in run_query(connection, "Q3")
        },
        "workload": {
            row["agent"]: row["ticket_count"] for row in run_query(connection, "Q5")
        },
        "by_category": per_category,
    }
