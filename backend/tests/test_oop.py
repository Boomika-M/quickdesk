import pytest

from app.domain.exceptions import (
    DuplicateTicketError,
    InvalidTicketError,
    InvalidTransitionError,
    PermissionDeniedError,
    QuickDeskError,
)
from app.domain.users import AGENT_ACTIONS, Admin, Agent, Employee, hash_password


def make_user(user_class, password="test-password"):
    return user_class(
        1,
        "Test User",
        "test.user@brightway.example",
        hash_password(password, rounds=4),
    )

# ---------- exceptions (P6) ----------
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

# ---------- users and passwords (P1) ----------
def test_password_is_stored_as_a_hash():
    hashed = hash_password("my-test-password", rounds=4)
    assert hashed != "my-test-password"
    assert hashed.startswith("$2")

def test_check_password_accepts_right_and_rejects_wrong():
    user = make_user(Employee, "right-pass")
    assert user.check_password("right-pass") is True
    assert user.check_password("wrong-pass") is False

def test_hash_is_not_a_public_attribute():
    user = make_user(Employee)
    assert not hasattr(user, "password_hash")
    assert not hasattr(user, "__password_hash")

def test_role_comes_from_the_subclass():
    assert make_user(Employee).role == "employee"
    assert make_user(Agent).role == "agent"
    assert make_user(Admin).role == "admin"

def test_repr_never_shows_the_password_hash():
    user = make_user(Agent)
    assert "$2" not in repr(user)
    assert "Agent(id=1" in repr(user)

# ---------- polymorphism with can_do (P2) ----------
@pytest.mark.parametrize(
    "user_class, expected",
    [(Employee, False), (Agent, True), (Admin, True)],
)
def test_same_call_gives_different_answers_for_change_status(user_class, expected):
    assert make_user(user_class).can_do("change_status") is expected

def test_employee_can_raise_and_comment_but_not_assign():
    employee = make_user(Employee)
    assert employee.can_do("create_ticket") is True
    assert employee.can_do("add_comment") is True
    assert employee.can_do("assign_ticket") is False

def test_admin_can_do_everything_an_agent_can():
    admin = make_user(Admin)
    for action in AGENT_ACTIONS:
        assert admin.can_do(action) is True

def test_only_admin_can_view_reports():
    assert make_user(Employee).can_do("view_reports") is False
    assert make_user(Agent).can_do("view_reports") is False
    assert make_user(Admin).can_do("view_reports") is True

def test_unknown_action_is_denied_for_every_role():
    for user_class in (Employee, Agent, Admin):
        assert make_user(user_class).can_do("delete_everything") is False