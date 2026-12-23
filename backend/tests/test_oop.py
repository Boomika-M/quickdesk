import inspect
import logging
from datetime import datetime, timedelta

import pytest

from app.domain.decorators import log_call, require_role
from app.domain.exceptions import (
    DuplicateTicketError,
    InvalidTicketError,
    InvalidTransitionError,
    PermissionDeniedError,
    QuickDeskError,
)
from app.domain.notifiers import ConsoleNotifier, FileNotifier, Notifier, notify_users
from app.domain.streaming import stream_tickets
from app.domain.summaries import count_by_status, open_ticket_titles, urgent_ticket_ids
from app.domain.tickets import PRIORITIES, Ticket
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


# ---------- tickets: priority and status rules (P3, P4) ----------
def make_ticket(**changes):
    values = {
        "ticket_id": 1,
        "title": "VPN not connecting",
        "description": "The VPN client shows an error after login.",
        "category_id": 1,
        "priority": "High",
        "requester_id": 10,
    }
    values.update(changes)
    return Ticket(**values)


def test_new_ticket_starts_open_with_a_created_time():
    ticket = make_ticket()
    assert ticket.status == "Open"
    assert ticket.assignee_id is None
    assert ticket.resolved_at is None
    assert isinstance(ticket.created_at, datetime)


def test_invalid_priority_in_constructor_is_rejected():
    with pytest.raises(InvalidTicketError):
        make_ticket(priority="Urgent")


def test_priority_setter_rejects_invalid_value():
    ticket = make_ticket()
    with pytest.raises(InvalidTicketError):
        ticket.priority = "high"
    assert ticket.priority == "High"


@pytest.mark.parametrize("value", PRIORITIES)
def test_priority_setter_accepts_all_four_values(value):
    ticket = make_ticket()
    ticket.priority = value
    assert ticket.priority == value


def test_empty_title_is_rejected():
    with pytest.raises(InvalidTicketError):
        make_ticket(title="   ")


def test_status_cannot_be_set_directly():
    ticket = make_ticket()
    with pytest.raises(AttributeError):
        ticket.status = "Closed"


def test_full_happy_path_open_to_closed():
    ticket = make_ticket()
    for step in ("InProgress", "Resolved", "Closed"):
        ticket.change_status(step)
        assert ticket.status == step


@pytest.mark.parametrize(
    "start, target",
    [
        ("Open", "Resolved"),
        ("Open", "Closed"),
        ("InProgress", "Open"),
        ("InProgress", "Closed"),
        ("Closed", "Open"),
        ("Closed", "InProgress"),
    ],
)
def test_invalid_transitions_raise(start, target):
    ticket = make_ticket(status=start)
    with pytest.raises(InvalidTransitionError):
        ticket.change_status(target)
    assert ticket.status == start


def test_resolved_ticket_can_be_reopened_and_clears_resolved_time():
    ticket = make_ticket(status="InProgress")
    ticket.change_status("Resolved")
    assert ticket.resolved_at is not None
    ticket.change_status("Open")
    assert ticket.status == "Open"
    assert ticket.resolved_at is None


def test_unknown_status_is_rejected():
    ticket = make_ticket()
    with pytest.raises(InvalidTicketError):
        ticket.change_status("Done")


def test_check_transition_raises_but_changes_nothing():
    ticket = make_ticket(status="Open")
    ticket.check_transition("InProgress")  # allowed: no error
    with pytest.raises(InvalidTransitionError):
        ticket.check_transition("Resolved")
    assert ticket.status == "Open"


def test_allowed_next_statuses():
    assert make_ticket(status="Resolved").allowed_next_statuses() == ["Closed", "Open"]
    assert make_ticket(status="Closed").allowed_next_statuses() == []


def test_sample_ticket_six_takes_24_hours():
    ticket = make_ticket(
        ticket_id=6,
        priority="Medium",
        created_at=datetime(2026, 11, 30, 9, 0),
    )
    ticket.change_status("InProgress")
    ticket.change_status("Resolved", when=datetime(2026, 12, 1, 9, 0))
    assert ticket.resolved_at - ticket.created_at == timedelta(hours=24)


# ---------- notifiers (P5) ----------
def test_notifier_is_abstract_and_cannot_be_created():
    with pytest.raises(TypeError):
        Notifier()


def test_subclass_without_send_cannot_be_created():
    class BrokenNotifier(Notifier):
        pass

    with pytest.raises(TypeError):
        BrokenNotifier()


def test_console_notifier_prints_the_message(capsys):
    ConsoleNotifier().send(make_user(Employee), "Ticket 1 created")
    output = capsys.readouterr().out
    assert "Test User" in output
    assert "Ticket 1 created" in output


def test_file_notifier_writes_one_line_per_message(tmp_path):
    log_file = tmp_path / "notes.log"
    notifier = FileNotifier(log_file)
    user = make_user(Agent)
    notifier.send(user, "first")
    notifier.send(user, "second")
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert lines[0].endswith("| first")
    assert "test.user@brightway.example" in lines[1]


def test_same_function_works_with_every_notifier_type(tmp_path, capsys):
    users = [make_user(Employee), make_user(Agent)]
    log_file = tmp_path / "all.log"
    for notifier in (ConsoleNotifier(), FileNotifier(log_file)):
        notify_users(notifier, users, "Ticket 5 is Critical")
    assert capsys.readouterr().out.count("Ticket 5 is Critical") == 2
    assert log_file.read_text(encoding="utf-8").count("Ticket 5 is Critical") == 2


def test_duck_typing_any_object_with_send_works():
    class ListNotifier:  # does NOT inherit from Notifier
        def __init__(self):
            self.sent = []

        def send(self, user, message):
            self.sent.append(message)

    notifier = ListNotifier()
    notify_users(notifier, [make_user(Employee)], "hello")
    assert notifier.sent == ["hello"]


# ---------- decorators (P7) ----------
def test_log_call_logs_function_name_and_time(caplog):
    @log_call
    def add_numbers(a, b):
        return a + b

    with caplog.at_level(logging.INFO, logger="quickdesk"):
        result = add_numbers(2, 3)
    assert result == 5
    assert "add_numbers" in caplog.text
    assert " ms" in caplog.text


def test_log_call_keeps_the_original_function_name():
    @log_call
    def original_name():
        return "ok"

    assert original_name.__name__ == "original_name"


def test_log_call_never_logs_the_arguments(caplog):
    @log_call
    def login(email, password):
        return True

    with caplog.at_level(logging.INFO, logger="quickdesk"):
        login("a@b.example", "secret-value-123")
    assert "secret-value-123" not in caplog.text


def test_log_call_still_logs_when_the_function_fails(caplog):
    @log_call
    def broken():
        raise ValueError("boom")

    with caplog.at_level(logging.INFO, logger="quickdesk"), pytest.raises(ValueError):
        broken()
    assert "broken" in caplog.text


@pytest.mark.parametrize("user_class", [Agent, Admin])
def test_require_role_allows_listed_roles(user_class):
    @require_role("agent", "admin")
    def change_status(user, ticket_id):
        return f"changed {ticket_id}"

    assert change_status(make_user(user_class), 7) == "changed 7"


def test_require_role_blocks_other_roles():
    @require_role("agent", "admin")
    def change_status(user, ticket_id):
        return "changed"

    with pytest.raises(PermissionDeniedError):
        change_status(make_user(Employee), 7)


def test_require_role_uses_a_custom_message():
    @require_role("agent", message="Only agents can change status")
    def change_status(user):
        return "changed"

    with pytest.raises(PermissionDeniedError) as error:
        change_status(make_user(Employee))
    assert error.value.message == "Only agents can change status"


def test_blocked_call_never_runs_the_function():
    calls = []

    @require_role("admin")
    def view_reports(user):
        calls.append("ran")

    with pytest.raises(PermissionDeniedError):
        view_reports(make_user(Agent))
    assert calls == []


def test_decorators_can_be_stacked(caplog):
    @log_call
    @require_role("admin")
    def view_reports(user):
        return "report"

    with caplog.at_level(logging.INFO, logger="quickdesk"):
        assert view_reports(make_user(Admin)) == "report"
    assert "view_reports" in caplog.text


# ---------- generator and summaries (P8) ----------
def make_fetcher(items, calls=None):
    def fetch_batch(limit, offset):
        if calls is not None:
            calls.append((limit, offset))
        return items[offset : offset + limit]

    return fetch_batch


def test_stream_gives_batches_of_the_requested_size(sample_tickets):
    batches = list(stream_tickets(4, make_fetcher(sample_tickets)))
    assert [len(batch) for batch in batches] == [4, 2]


def test_batch_size_larger_than_the_data_gives_one_batch(sample_tickets):
    batches = list(stream_tickets(100, make_fetcher(sample_tickets)))
    assert len(batches) == 1
    assert len(batches[0]) == 6


def test_empty_source_gives_no_batches():
    assert list(stream_tickets(3, make_fetcher([]))) == []


def test_batch_size_below_one_is_rejected(sample_tickets):
    with pytest.raises(ValueError):
        list(stream_tickets(0, make_fetcher(sample_tickets)))


def test_stream_is_a_lazy_generator(sample_tickets):
    calls = []
    stream = stream_tickets(2, make_fetcher(sample_tickets, calls))
    assert inspect.isgenerator(stream)
    assert calls == []  # nothing is read until we ask for the first batch
    next(stream)
    assert calls == [(2, 0)]


def test_every_ticket_arrives_once_and_in_order(sample_tickets):
    streamed = [
        ticket
        for batch in stream_tickets(4, make_fetcher(sample_tickets))
        for ticket in batch
    ]
    assert [ticket.id for ticket in streamed] == [1, 2, 3, 4, 5, 6]


def test_count_by_status_matches_query_q2(sample_tickets):
    assert count_by_status(sample_tickets) == {
        "Open": 3,
        "InProgress": 1,
        "Resolved": 2,
        "Closed": 0,
    }


def test_count_by_status_of_an_empty_list_is_all_zero():
    assert count_by_status([]) == {
        "Open": 0,
        "InProgress": 0,
        "Resolved": 0,
        "Closed": 0,
    }


def test_urgent_ticket_ids_are_high_or_critical(sample_tickets):
    assert urgent_ticket_ids(sample_tickets) == [1, 2, 5]


def test_open_ticket_titles_use_filter_and_map(sample_tickets):
    assert open_ticket_titles(sample_tickets) == [
        "VPN not connecting",
        "Printer jam on floor 2",
        "Email sync failing",
    ]


def test_summaries_work_on_streamed_batches(sample_tickets):
    streamed = [
        ticket
        for batch in stream_tickets(2, make_fetcher(sample_tickets))
        for ticket in batch
    ]
    assert count_by_status(streamed)["Open"] == 3
    assert urgent_ticket_ids(streamed) == [1, 2, 5]


def test_restore_status_skips_the_transition_rules():
    ticket = make_ticket(status="InProgress")
    ticket.restore_status("Open")
    assert ticket.status == "Open"


def test_restore_status_rejects_an_unknown_status():
    ticket = make_ticket()
    with pytest.raises(InvalidTicketError):
        ticket.restore_status("Done")
