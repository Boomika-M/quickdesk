import sqlite3

import pytest

from app.db.connection import connect, create_schema


@pytest.fixture
def connection():
    conn = connect()  # a fresh in-memory database for every test
    create_schema(conn)
    yield conn
    conn.close()


def add_base_rows(conn):
    """One department, two categories and two users, so tickets have parents."""
    conn.execute("INSERT INTO departments (id, name) VALUES (?, ?)", (1, "Finance"))
    conn.execute("INSERT INTO categories (id, name) VALUES (?, ?)", (1, "Hardware"))
    conn.execute(
        "INSERT INTO users (id, name, email, password_hash, role, department_id) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (1, "Asha", "asha@brightway.example", "fake-hash", "employee", 1),
    )
    conn.execute(
        "INSERT INTO users (id, name, email, password_hash, role, department_id) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (2, "Latha", "latha@brightway.example", "fake-hash", "agent", 1),
    )


def insert_ticket(conn, **changes):
    values = {
        "title": "Laptop battery drains fast",
        "description": "The battery drops to zero within one hour.",
        "category_id": 1,
        "priority": "High",
        "status": "Open",
        "requester_id": 1,
        "assignee_id": None,
        "created_at": "2026-12-01 10:30:00",
        "resolved_at": None,
    }
    values.update(changes)
    conn.execute(
        "INSERT INTO tickets (title, description, category_id, priority, status, "
        "requester_id, assignee_id, created_at, resolved_at) "
        "VALUES (:title, :description, :category_id, :priority, :status, "
        ":requester_id, :assignee_id, :created_at, :resolved_at)",
        values,
    )


def test_all_six_tables_exist(connection):
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    assert {row["name"] for row in rows} == {
        "departments",
        "users",
        "categories",
        "tickets",
        "ticket_comments",
        "ticket_history",
    }


def test_foreign_keys_are_switched_on(connection):
    assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1


def test_department_name_is_unique(connection):
    connection.execute("INSERT INTO departments (name) VALUES (?)", ("HR",))
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute("INSERT INTO departments (name) VALUES (?)", ("HR",))


def test_email_must_be_unique(connection):
    add_base_rows(connection)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO users (name, email, password_hash, role, department_id) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Copy", "asha@brightway.example", "fake-hash", "employee", 1),
        )


def test_user_needs_an_existing_department(connection):
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO users (name, email, password_hash, role, department_id) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Ghost", "ghost@brightway.example", "fake-hash", "employee", 99),
        )


def test_role_must_be_a_known_one(connection):
    add_base_rows(connection)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO users (name, email, password_hash, role, department_id) "
            "VALUES (?, ?, ?, ?, ?)",
            ("Boss", "boss@brightway.example", "fake-hash", "superuser", 1),
        )


def test_ticket_priority_and_status_must_be_valid(connection):
    add_base_rows(connection)
    with pytest.raises(sqlite3.IntegrityError):
        insert_ticket(connection, priority="Urgent")
    with pytest.raises(sqlite3.IntegrityError):
        insert_ticket(connection, status="Done")


def test_ticket_needs_a_title(connection):
    add_base_rows(connection)
    with pytest.raises(sqlite3.IntegrityError):
        insert_ticket(connection, title=None)


def test_ticket_assignee_can_be_empty(connection):
    add_base_rows(connection)
    insert_ticket(connection, assignee_id=None)
    row = connection.execute("SELECT assignee_id FROM tickets").fetchone()
    assert row["assignee_id"] is None


def test_resolved_time_cannot_be_before_created_time(connection):
    add_base_rows(connection)
    with pytest.raises(sqlite3.IntegrityError):
        insert_ticket(
            connection,
            status="Resolved",
            created_at="2026-12-02 10:00:00",
            resolved_at="2026-12-01 10:00:00",
        )


def test_category_parent_must_exist(connection):
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO categories (name, parent_id) VALUES (?, ?)", ("Lost", 99)
        )


def test_comment_needs_an_existing_ticket(connection):
    add_base_rows(connection)
    with pytest.raises(sqlite3.IntegrityError):
        connection.execute(
            "INSERT INTO ticket_comments (ticket_id, author_id, body, created_at) "
            "VALUES (?, ?, ?, ?)",
            (99, 1, "Hello", "2026-12-01 11:00:00"),
        )
