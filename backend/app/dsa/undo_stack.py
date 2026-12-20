"""Undo stack for agent actions (requirement D2)."""

from dataclasses import dataclass

from app.domain.exceptions import InvalidTicketError

STATUS_CHANGE = "status"
ASSIGNMENT = "assign"


@dataclass(frozen=True)
class Action:
    """One thing an agent did, with enough detail to reverse it."""

    kind: str
    ticket_id: int
    old_value: object
    new_value: object
    old_resolved_at: object = None

    def describe(self):
        return f"{self.kind} T{self.ticket_id}: {self.old_value} -> {self.new_value}"


class UndoStack:
    """Stack (last in, first out) that remembers only the last few actions."""

    def __init__(self, limit=5):
        self._items = []
        self._limit = limit

    def push(self, action):
        """Add an action on top. O(1): at most `limit` items ever move."""
        if len(self._items) == self._limit:
            del self._items[0]  # forget the oldest action
        self._items.append(action)

    def pop(self):
        """Remove and return the most recent action, or None. O(1)."""
        if not self._items:
            return None
        return self._items.pop()

    def peek(self):
        """Return the most recent action without removing it, or None."""
        if not self._items:
            return None
        return self._items[-1]

    def items(self):
        """A copy of the stored actions, oldest first (for display)."""
        return list(self._items)

    def __len__(self):
        return len(self._items)


def record_status_change(stack, ticket, new_status, when=None):
    """Change a ticket's status and remember how to undo it."""
    old_status = ticket.status
    old_resolved_at = ticket.resolved_at
    ticket.change_status(new_status, when)  # raises if the move is not allowed
    stack.push(
        Action(STATUS_CHANGE, ticket.id, old_status, new_status, old_resolved_at)
    )


def record_assignment(stack, ticket, agent_id):
    """Assign a ticket and remember how to undo it."""
    old_assignee = ticket.assignee_id
    ticket.assignee_id = agent_id
    stack.push(Action(ASSIGNMENT, ticket.id, old_assignee, agent_id))


def undo_last(stack, tickets_by_id):
    """Reverse the most recent action. Returns it, or None if nothing to undo."""
    action = stack.peek()
    if action is None:
        return None
    ticket = tickets_by_id.get(action.ticket_id)
    if ticket is None:
        raise InvalidTicketError(f"Ticket {action.ticket_id} not found")

    if action.kind == STATUS_CHANGE:
        ticket.restore_status(action.old_value, action.old_resolved_at)
    elif action.kind == ASSIGNMENT:
        ticket.assignee_id = action.old_value

    stack.pop()
    return action
