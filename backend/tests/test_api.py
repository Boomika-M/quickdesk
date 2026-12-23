"""API tests (Stage 4): status codes, the error format, roles checked on the
server, and the Section 6.3 and 6.4 examples from the project PDF.

Each test gets its own database file in a temporary folder.
"""

import logging
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.tokens import InvalidTokenError, create_token, read_token
from app.config import Settings
from app.domain.notifiers import Notifier
from app.main import create_app

FAKE_DEMO_PASSWORD = "Test@1234"  # the fake password of every sample user
SECRET = "test-secret-key-that-is-long-enough"
REACT_ORIGIN = "http://localhost:5173"
NEW_TICKET = {
    "title": "Keyboard keys stuck",
    "description": "Several keys on my laptop keyboard stick when typing.",
    "category_id": 4,
    "priority": "Medium",
}


class FakeClock:
    """A clock the test can move, so the 24-hour rule can be tested."""

    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


class ListNotifier(Notifier):
    """Keeps the messages in a list instead of printing them."""

    def __init__(self):
        self.messages = []

    def send(self, user, message):
        self.messages.append((user.name, message))


@pytest.fixture
def clock():
    return FakeClock(datetime(2026, 12, 3, 9, 12))  # the time in the PDF example


@pytest.fixture
def notifier():
    return ListNotifier()


@pytest.fixture
def settings(tmp_path):
    return Settings(
        secret_key=SECRET,
        database_path=str(tmp_path / "quickdesk.db"),
        frontend_origin=REACT_ORIGIN,
        log_file=str(tmp_path / "quickdesk.log"),
        notification_file=str(tmp_path / "notifications.log"),
    )


@pytest.fixture
def client(settings, notifier, clock):
    with TestClient(create_app(settings, notifier, clock)) as test_client:
        yield test_client


def login(client, name):
    response = client.post(
        "/api/auth/login",
        json={"email": f"{name}@brightway.example", "password": FAKE_DEMO_PASSWORD},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def error_of(response):
    return response.json()["error"]


# ---------- login and tokens (401) ----------


def test_login_returns_a_token_and_the_user(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "kiran@brightway.example", "password": FAKE_DEMO_PASSWORD},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token"]
    assert body["user"] == {
        "id": 12,
        "name": "Kiran",
        "email": "kiran@brightway.example",
        "role": "agent",
    }


def test_wrong_password_gives_401_and_is_logged_without_the_password(client, caplog):
    caplog.set_level(logging.WARNING, logger="quickdesk")
    response = client.post(
        "/api/auth/login",
        json={"email": "dev@brightway.example", "password": "WrongPass1"},
    )
    assert response.status_code == 401
    assert error_of(response) == {
        "code": "UNAUTHORIZED",
        "message": "Wrong email or password",
    }
    assert "Failed login for email dev@brightway.example" in caplog.text
    assert "WrongPass1" not in caplog.text


def test_request_without_a_token_gives_401(client):
    response = client.get("/api/tickets")
    assert response.status_code == 401
    assert error_of(response)["code"] == "UNAUTHORIZED"


def test_changed_token_gives_401(client):
    headers = login(client, "dev")
    # Change the user id inside the token from 1 (Dev) to 14 (the admin).
    token = headers["Authorization"].removeprefix("Bearer ")
    forged = "14" + token[token.index(".") :]
    response = client.get(
        "/api/reports/summary", headers={"Authorization": f"Bearer {forged}"}
    )
    assert response.status_code == 401


def test_token_expires_and_rejects_a_wrong_key():
    token = create_token(1, SECRET, hours=8, now=1_000_000)
    assert read_token(token, SECRET, now=1_000_000) == 1
    with pytest.raises(InvalidTokenError, match="expired"):
        read_token(token, SECRET, now=1_000_000 + 8 * 3600 + 1)
    with pytest.raises(InvalidTokenError, match="signature"):
        read_token(token, "another-secret-key-of-the-same-size", now=1_000_000)


# ---------- creating tickets (201, 409, 422, 400) ----------


def test_create_ticket_gives_201_like_the_pdf_example(client):
    response = client.post(
        "/api/tickets", json=NEW_TICKET, headers=login(client, "dev")
    )
    assert response.status_code == 201
    body = response.json()
    assert {key: body[key] for key in ("id", "status", "priority", "created_at")} == {
        "id": 7,
        "status": "Open",
        "priority": "Medium",
        "created_at": "2026-12-03T09:12:00",
    }
    assert body["requester"] == "Dev"
    assert body["category"] == "Laptop"


def test_short_title_gives_422_with_the_pdf_message(client):
    response = client.post(
        "/api/tickets", json={**NEW_TICKET, "title": "Hi"}, headers=login(client, "dev")
    )
    assert response.status_code == 422
    assert error_of(response) == {
        "code": "VALIDATION_ERROR",
        "message": "title must be at least 5 characters",
    }


def test_missing_category_short_description_and_extra_field_give_422(client):
    body = {"title": "Keyboard keys stuck", "description": "Too short", "role": "admin"}
    response = client.post("/api/tickets", json=body, headers=login(client, "dev"))
    assert response.status_code == 422
    message = error_of(response)["message"]
    assert "description must be at least 20 characters" in message
    assert "category_id is required" in message
    assert "role is not allowed" in message


def test_unknown_category_gives_422_and_saves_nothing(client):
    headers = login(client, "dev")
    response = client.post(
        "/api/tickets", json={**NEW_TICKET, "category_id": 99}, headers=headers
    )
    assert response.status_code == 422
    assert error_of(response)["message"] == "category_id 99 does not exist"
    assert len(client.get("/api/tickets", headers=headers).json()) == 2


def test_body_that_is_not_json_gives_400(client):
    headers = {**login(client, "dev"), "Content-Type": "application/json"}
    response = client.post("/api/tickets", content="{not json", headers=headers)
    assert response.status_code == 400
    assert error_of(response)["code"] == "BAD_REQUEST"


def test_duplicate_within_24_hours_gives_409_like_the_pdf(settings, notifier):
    # Dec 1, 12:00 is three hours after ticket 1 was created.
    clock = FakeClock(datetime(2026, 12, 1, 12, 0))
    with TestClient(create_app(settings, notifier, clock)) as client:
        headers = login(client, "dev")
        body = {**NEW_TICKET, "title": "  VPN not connecting  ", "category_id": 1}
        response = client.post("/api/tickets", json=body, headers=headers)
        assert response.status_code == 409
        assert response.json() == {
            "error": {
                "code": "DUPLICATE_TICKET",
                "message": "Possible duplicate of ticket 1",
            }
        }
        # One day later the same title is allowed again.
        clock.now = datetime(2026, 12, 2, 9, 1)
        assert (
            client.post("/api/tickets", json=body, headers=headers).status_code == 201
        )


def test_duplicate_check_ignores_capitals_and_spaces(client):
    headers = login(client, "dev")
    assert (
        client.post("/api/tickets", json=NEW_TICKET, headers=headers).status_code == 201
    )
    again = {**NEW_TICKET, "title": "  KEYBOARD keys STUCK "}
    response = client.post("/api/tickets", json=again, headers=headers)
    assert response.status_code == 409
    assert error_of(response)["message"] == "Possible duplicate of ticket 7"


# ---------- roles checked on the server (403) and 404 ----------


def test_employee_cannot_change_status_like_the_pdf_example(client):
    response = client.patch(
        "/api/tickets/3", json={"status": "Resolved"}, headers=login(client, "meena")
    )
    assert response.status_code == 403
    assert error_of(response) == {
        "code": "FORBIDDEN",
        "message": "Only agents can change status",
    }
    agent = login(client, "kiran")
    assert client.get("/api/tickets/3", headers=agent).json()["status"] == "Open"


def test_employee_sees_only_own_tickets(client):
    headers = login(client, "dev")
    ids = [
        ticket["id"] for ticket in client.get("/api/tickets", headers=headers).json()
    ]
    assert ids == [5, 1]  # newest first
    response = client.get("/api/tickets/2", headers=headers)  # Asha's ticket
    assert response.status_code == 403


def test_agent_sees_every_ticket(client):
    tickets = client.get("/api/tickets", headers=login(client, "kiran")).json()
    assert len(tickets) == 6


def test_only_admin_can_see_reports_and_add_categories(client):
    agent = login(client, "kiran")
    assert client.get("/api/reports/summary", headers=agent).status_code == 403
    response = client.post("/api/categories", json={"name": "Monitor"}, headers=agent)
    assert response.status_code == 403
    assert error_of(response)["message"] == "Only admins can manage categories"


def test_employee_cannot_use_the_agent_queue(client):
    response = client.get("/api/agent/next", headers=login(client, "dev"))
    assert response.status_code == 403


def test_missing_ticket_and_unknown_endpoint_give_404(client):
    headers = login(client, "kiran")
    response = client.get("/api/tickets/999", headers=headers)
    assert response.status_code == 404
    assert error_of(response) == {
        "code": "NOT_FOUND",
        "message": "Ticket 999 not found",
    }
    assert client.get("/api/nothing-here", headers=headers).status_code == 404


# ---------- filters and the search box ----------


def test_filters_and_sort_by_priority(client):
    headers = login(client, "kiran")
    response = client.get(
        "/api/tickets", params={"status": "Open", "sort": "priority"}, headers=headers
    )
    assert [ticket["id"] for ticket in response.json()] == [5, 1, 3]


def test_bad_filter_value_gives_422(client):
    response = client.get(
        "/api/tickets",
        params={"sort": "id; DROP TABLE tickets"},
        headers=login(client, "kiran"),
    )
    assert response.status_code == 422


def test_sql_injection_in_the_search_box_is_harmless(client):
    headers = login(client, "kiran")
    response = client.get(
        "/api/tickets", params={"q": "'; DROP TABLE tickets; --"}, headers=headers
    )
    assert response.status_code == 200
    assert response.json() == []
    assert len(client.get("/api/tickets", headers=headers).json()) == 6


# ---------- agent queue, status changes and undo (D1, D2, P4) ----------


def test_next_ticket_follows_priority_then_age(client):
    headers = login(client, "kiran")
    first = client.get("/api/agent/next", headers=headers).json()
    assert first["ticket"]["id"] == 5  # Critical
    # Take it: assign to me and start work. It leaves the Open queue.
    client.patch(
        "/api/tickets/5",
        json={"assignee_id": 12, "status": "InProgress"},
        headers=headers,
    )
    assert client.get("/api/agent/next", headers=headers).json()["ticket"]["id"] == 1
    client.patch("/api/tickets/1", json={"status": "InProgress"}, headers=headers)
    # Ticket 2 is already InProgress, so the next Open one is ticket 3 (Low).
    assert client.get("/api/agent/next", headers=headers).json()["ticket"]["id"] == 3


def test_undo_matches_the_pdf_example(client):
    headers = login(client, "kiran")
    client.patch("/api/tickets/5", json={"assignee_id": 12}, headers=headers)
    client.patch("/api/tickets/5", json={"status": "InProgress"}, headers=headers)
    actions = client.get("/api/agent/actions", headers=headers).json()
    assert [action["text"] for action in actions] == [
        "assign T5: None -> 12",
        "status T5: Open -> InProgress",
    ]

    response = client.post("/api/agent/undo", headers=headers)
    assert response.status_code == 200
    assert response.json()["ticket"]["status"] == "Open"
    actions = client.get("/api/agent/actions", headers=headers).json()
    assert [action["text"] for action in actions] == ["assign T5: None -> 12"]


def test_undo_of_an_assignment_puts_back_nobody(client):
    headers = login(client, "kiran")
    client.patch("/api/tickets/3", json={"assignee_id": 13}, headers=headers)
    response = client.post("/api/agent/undo", headers=headers)
    assert response.json()["ticket"]["assignee_id"] is None
    timeline = client.get("/api/tickets/3/history", headers=headers).json()["timeline"]
    assert timeline == ("Created by Meena -> Assigned to Latha -> Unassigned -> end")


def test_nothing_to_undo_gives_409(client):
    response = client.post("/api/agent/undo", headers=login(client, "latha"))
    assert response.status_code == 409
    assert error_of(response)["code"] == "NOTHING_TO_UNDO"


def test_not_allowed_status_change_gives_409_and_changes_nothing(client):
    headers = login(client, "kiran")
    response = client.patch(
        "/api/tickets/5", json={"status": "Closed"}, headers=headers
    )
    assert response.status_code == 409
    assert error_of(response) == {
        "code": "INVALID_TRANSITION",
        "message": "Cannot change status from Open to Closed",
    }
    assert client.get("/api/tickets/5", headers=headers).json()["status"] == "Open"
    assert client.get("/api/agent/actions", headers=headers).json() == []


def test_assign_with_not_allowed_status_saves_nothing(client):
    # Found in review: the assignment used to be saved before the status was
    # checked, so this answered 409 but T3 was still given to Latha.
    headers = login(client, "kiran")
    response = client.patch(
        "/api/tickets/3",
        json={"assignee_id": 13, "status": "Resolved"},
        headers=headers,
    )
    assert response.status_code == 409
    assert error_of(response)["code"] == "INVALID_TRANSITION"
    ticket = client.get("/api/tickets/3", headers=headers).json()
    assert ticket["assignee_id"] is None
    assert ticket["status"] == "Open"
    assert client.get("/api/agent/actions", headers=headers).json() == []


def test_unknown_email_still_does_a_bcrypt_check(client, monkeypatch):
    # Without the extra check an unknown email answers faster than a wrong
    # password, which tells an attacker which emails exist.
    import bcrypt

    calls = []
    real_checkpw = bcrypt.checkpw

    def counting_checkpw(password, hashed):
        calls.append(password)
        return real_checkpw(password, hashed)

    monkeypatch.setattr(bcrypt, "checkpw", counting_checkpw)
    response = client.post(
        "/api/auth/login",
        json={"email": "nobody@brightway.example", "password": "WrongPass1"},
    )
    assert response.status_code == 401
    assert error_of(response)["message"] == "Wrong email or password"
    assert len(calls) == 1


def test_assigning_to_an_employee_gives_422(client):
    headers = login(client, "kiran")
    response = client.patch("/api/tickets/3", json={"assignee_id": 1}, headers=headers)
    assert response.status_code == 422
    assert error_of(response)["message"] == "User 1 is not an agent"


def test_empty_change_gives_422(client):
    response = client.patch("/api/tickets/3", json={}, headers=login(client, "kiran"))
    assert response.status_code == 422
    assert error_of(response)["message"] == "Send status, assignee_id or both"


def test_resolving_sets_resolved_time_and_notifies_the_requester(client, notifier):
    headers = login(client, "latha")
    response = client.patch(
        "/api/tickets/2", json={"status": "Resolved"}, headers=headers
    )
    assert response.json()["resolved_at"] == "2026-12-03T09:12:00"
    assert notifier.messages == [("Asha", "Ticket 2 is now Resolved")]


# ---------- detail, comments, history, categories and reports ----------


def test_history_of_ticket_2_matches_the_pdf_timeline(client):
    response = client.get("/api/tickets/2/history", headers=login(client, "asha"))
    assert response.json()["timeline"] == (
        "Created by Asha -> Assigned to Latha -> Status Open to InProgress -> end"
    )


def test_comment_is_saved_and_shown_in_the_detail(client):
    headers = login(client, "dev")
    response = client.post(
        "/api/tickets/5/comments", json={"body": "  Still failing.  "}, headers=headers
    )
    assert response.status_code == 201
    assert response.json()["body"] == "Still failing."
    detail = client.get("/api/tickets/5", headers=headers).json()
    assert [comment["author"] for comment in detail["comments"]][-1] == "Dev"


def test_category_tree_is_nested(client):
    tree = client.get("/api/categories/tree", headers=login(client, "dev")).json()
    hardware = tree[1]
    assert hardware["name"] == "Hardware"
    assert [child["name"] for child in hardware["children"]] == ["Laptop", "Printer"]
    assert hardware["children"][0]["children"][0]["name"] == "Battery"


def test_admin_adds_a_category(client):
    admin = login(client, "nisha")
    response = client.post(
        "/api/categories", json={"name": "Monitor", "parent_id": 2}, headers=admin
    )
    assert response.status_code == 201
    tree = client.get("/api/categories/tree", headers=admin).json()
    assert "Monitor" in [child["name"] for child in tree[1]["children"]]


def test_report_summary_matches_q2_q3_and_q5(client):
    response = client.get("/api/reports/summary", headers=login(client, "nisha"))
    assert response.status_code == 200
    report = response.json()
    assert report["total_tickets"] == 6
    assert report["by_status"] == {"Open": 3, "InProgress": 1, "Resolved": 2}
    assert report["avg_resolution_hours"] == {"Hardware": 24.0, "Software": 20.0}
    assert report["workload"] == {"Kiran": 2, "Latha": 2}
    assert report["by_category"] == {"Network": 1, "Hardware": 3, "Software": 2}


# ---------- CORS and logging ----------


def test_cors_allows_only_the_react_origin(client):
    preflight = {"Access-Control-Request-Method": "GET"}
    allowed = client.options(
        "/api/tickets", headers={**preflight, "Origin": REACT_ORIGIN}
    )
    assert allowed.headers.get("access-control-allow-origin") == REACT_ORIGIN
    other = client.options(
        "/api/tickets", headers={**preflight, "Origin": "http://evil.example"}
    )
    assert "access-control-allow-origin" not in other.headers


def test_log_file_never_contains_passwords_or_tokens(client, settings):
    headers = login(client, "kiran")
    client.get("/api/tickets", headers=headers)
    client.post(
        "/api/auth/login",
        json={"email": "kiran@brightway.example", "password": "NotMyPassword9"},
    )
    log_text = Path(settings.log_file).read_text(encoding="utf-8")
    token = headers["Authorization"].removeprefix("Bearer ")
    assert "GET /api/tickets -> 200" in log_text
    assert FAKE_DEMO_PASSWORD not in log_text
    assert "NotMyPassword9" not in log_text
    assert token not in log_text
