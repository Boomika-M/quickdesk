"""Ticket class for QuickDesk (requirements P3 and P4)."""

from datetime import datetime

from app.domain.exceptions import InvalidTicketError, InvalidTransitionError

PRIORITIES = ("Low", "Medium", "High", "Critical")
STATUSES = ("Open", "InProgress", "Resolved", "Closed")
# Each status maps to the statuses it is allowed to move to.
ALLOWED_TRANSITIONS = {
    "Open": {"InProgress"},
    "InProgress": {"Resolved"},
    "Resolved": {"Closed", "Open"},
    "Closed": set(),
}


class Ticket:
    """One IT support ticket."""

    def __init__(
        self,
        ticket_id,
        title,
        description,
        category_id,
        priority,
        requester_id,
        assignee_id=None,
        status="Open",
        created_at=None,
        resolved_at=None,
    ):
        if not title or not title.strip():
            raise InvalidTicketError("Title must not be empty")
        if status not in STATUSES:
            raise InvalidTicketError(f"Unknown status: {status}")

        self.id = ticket_id
        self.title = title.strip()
        self.description = description
        self.category_id = category_id
        self.requester_id = requester_id
        self.assignee_id = assignee_id
        self.created_at = created_at or datetime.now()
        self.resolved_at = resolved_at
        self._status = status
        self.priority = priority  # goes through the setter below

    # ----- priority (P3) -----
    @property
    def priority(self):
        return self._priority

    @priority.setter
    def priority(self, value):
        if value not in PRIORITIES:
            raise InvalidTicketError(
                f"Priority must be one of: {', '.join(PRIORITIES)}"
            )
        self._priority = value

    # ----- status (P4) -----
    @property
    def status(self):
        """Read-only. Change it with change_status()."""
        return self._status

    def allowed_next_statuses(self):
        return sorted(ALLOWED_TRANSITIONS[self._status])

    def check_transition(self, new_status):
        """Raise if the move is not allowed. Changes nothing, so a caller can
        check the move before it saves anything else."""
        if new_status not in STATUSES:
            raise InvalidTicketError(f"Unknown status: {new_status}")
        if new_status not in ALLOWED_TRANSITIONS[self._status]:
            raise InvalidTransitionError(
                f"Cannot change status from {self._status} to {new_status}"
            )

    def change_status(self, new_status, when=None):
        self.check_transition(new_status)
        self._status = new_status
        if new_status == "Resolved":
            self.resolved_at = when or datetime.now()
        elif new_status == "Open":
            self.resolved_at = None

    def restore_status(self, status, resolved_at=None):
        """Put back an earlier status. Used only by undo, so it skips the
        transition rules on purpose."""
        if status not in STATUSES:
            raise InvalidTicketError(f"Unknown status: {status}")
        self._status = status
        self.resolved_at = resolved_at

    def __repr__(self):
        return f"Ticket(id={self.id}, {self._priority}, {self._status})"
