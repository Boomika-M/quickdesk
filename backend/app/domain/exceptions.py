# For P6
class QuickDeskError(Exception):
    """Base class for every QuickDesk business-rule error."""

    code = "QUICKDESK_ERROR"

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class InvalidTicketError(QuickDeskError):
    """A ticket field has a value that is not allowed."""

    code = "VALIDATION_ERROR"


class InvalidTransitionError(QuickDeskError):
    """A status change is not one of the allowed moves."""

    code = "INVALID_TRANSITION"


class PermissionDeniedError(QuickDeskError):
    """The user's role is not allowed to do this action."""

    code = "FORBIDDEN"


class DuplicateTicketError(QuickDeskError):
    """The same requester sent the same title within 24 hours."""

    code = "DUPLICATE_TICKET"

    def __init__(self, original_ticket_id):
        super().__init__(f"Possible duplicate of ticket {original_ticket_id}")
        self.original_ticket_id = original_ticket_id
