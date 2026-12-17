import pytest

from app.domain.exceptions import (
    DuplicateTicketError,
    InvalidTicketError,
    InvalidTransitionError,
    PermissionDeniedError,
    QuickDeskError,
)


def test_all_custom_errors_share_one_base():
    for error_class in (
        InvalidTicketError,
        InvalidTransitionError,
        PermissionDeniedError,
        DuplicateTicketError,
    ):
        assert issubclass(error_class, QuickDeskError)

def test_error_carries_message_and_code():
    error = InvalidTransitionError("Open to Closed is not allowed")
    assert error.message == "Open to Closed is not allowed"
    assert error.code == "INVALID_TRANSITION"

def test_duplicate_error_names_original_ticket():
    error = DuplicateTicketError(1)
    assert error.original_ticket_id == 1
    assert "ticket 1" in str(error)

def test_base_class_catches_a_child_error():
    with pytest.raises(QuickDeskError):
        raise PermissionDeniedError("Only agents can change status")