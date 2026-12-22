import re
import sqlite3
from datetime import datetime
from pathlib import Path

import bcrypt
import pytest

from app.db.assignments import assign_ticket
from app.db.connection import connect, create_schema, load_sample_data
from app.db.demo_index import main as run_index_demo
from app.db.demo_transaction import main as run_demo
from app.db.queries import load_queries, run_query
from app.db.query_plan import create_index, find_tickets, plan_for
from app.domain.exceptions import InvalidTicketError
from app.dsa.category_tree import build_category_tree, print_tree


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


# ---------- sample data from Section 6 of the PDF ----------

FAKE_DEMO_PASSWORD = "Test@1234"


@pytest.fixture
def sample_db():
    conn = connect()
    create_schema(conn)
    load_sample_data(conn)
    yield conn
    conn.close()


def count_rows(conn, table):
    # table names come from the fixed list below, never from a user
    queries = {
        "departments": "SELECT COUNT(*) FROM departments",
        "users": "SELECT COUNT(*) FROM users",
        "categories": "SELECT COUNT(*) FROM categories",
        "tickets": "SELECT COUNT(*) FROM tickets",
        "ticket_history": "SELECT COUNT(*) FROM ticket_history",
        "ticket_comments": "SELECT COUNT(*) FROM ticket_comments",
    }
    return conn.execute(queries[table]).fetchone()[0]


def test_sample_data_loads_the_expected_number_of_rows(sample_db):
    assert count_rows(sample_db, "departments") == 4
    assert count_rows(sample_db, "users") == 6
    assert count_rows(sample_db, "categories") == 7
    assert count_rows(sample_db, "tickets") == 6
    assert count_rows(sample_db, "ticket_history") == 15
    assert count_rows(sample_db, "ticket_comments") == 3


def test_sample_users_have_the_right_roles(sample_db):
    rows = sample_db.execute("SELECT name, role FROM users ORDER BY id").fetchall()
    assert [(row["name"], row["role"]) for row in rows] == [
        ("Dev", "employee"),
        ("Asha", "employee"),
        ("Meena", "employee"),
        ("Kiran", "agent"),
        ("Latha", "agent"),
        ("Nisha", "admin"),
    ]


def test_sample_password_hashes_match_the_fake_demo_password(sample_db):
    rows = sample_db.execute("SELECT password_hash FROM users").fetchall()
    for row in rows:
        assert bcrypt.checkpw(
            FAKE_DEMO_PASSWORD.encode("utf-8"), row["password_hash"].encode("utf-8")
        )


def test_sample_tickets_match_the_pdf_table(sample_db):
    rows = sample_db.execute(
        "SELECT t.id, t.title, c.name AS category, t.priority, t.status, "
        "r.name AS requester, a.name AS assignee "
        "FROM tickets t "
        "JOIN categories c ON c.id = t.category_id "
        "JOIN users r ON r.id = t.requester_id "
        "LEFT JOIN users a ON a.id = t.assignee_id "
        "ORDER BY t.id"
    ).fetchall()
    assert [tuple(row) for row in rows] == [
        (1, "VPN not connecting", "Network", "High", "Open", "Dev", "Kiran"),
        (
            2,
            "Laptop battery drains fast",
            "Hardware",
            "High",
            "InProgress",
            "Asha",
            "Latha",
        ),
        (3, "Printer jam on floor 2", "Hardware", "Low", "Open", "Meena", None),
        (
            4,
            "Cannot open Excel files",
            "Software",
            "Medium",
            "Resolved",
            "Asha",
            "Kiran",
        ),
        (5, "Email sync failing", "Software", "Critical", "Open", "Dev", None),
        (6, "Monitor flickering", "Hardware", "Medium", "Resolved", "Meena", "Latha"),
    ]


def test_sql_sample_data_agrees_with_the_python_sample_tickets(
    sample_db, sample_tickets
):
    rows = sample_db.execute("SELECT * FROM tickets ORDER BY id").fetchall()
    for row, ticket in zip(rows, sample_tickets, strict=True):
        assert row["id"] == ticket.id
        assert row["category_id"] == ticket.category_id
        assert row["priority"] == ticket.priority
        assert row["status"] == ticket.status
        assert row["requester_id"] == ticket.requester_id
        assert row["assignee_id"] == ticket.assignee_id
        assert row["created_at"] == ticket.created_at.strftime("%Y-%m-%d %H:%M:%S")


def test_ticket_two_history_is_created_assigned_then_in_progress(sample_db):
    rows = sample_db.execute(
        "SELECT event, old_value, new_value FROM ticket_history "
        "WHERE ticket_id = ? ORDER BY created_at",
        (2,),
    ).fetchall()
    assert [tuple(row) for row in rows] == [
        ("created", None, None),
        ("assigned", None, "13"),
        ("status", "Open", "InProgress"),
    ]


def test_categories_from_the_database_build_the_pdf_tree(sample_db, capsys):
    rows = [
        (row["id"], row["name"], row["parent_id"])
        for row in sample_db.execute(
            "SELECT id, name, parent_id FROM categories ORDER BY id"
        )
    ]
    print_tree(build_category_tree(rows))
    assert capsys.readouterr().out == (
        "Network\nHardware\n  Laptop\n    Battery\n  Printer\nSoftware\n  Office\n"
    )


# ---------- queries Q1 to Q6 (S2) against the PDF's expected results ----------


def test_queries_file_has_q1_to_q6():
    assert {"Q1", "Q2", "Q3", "Q4", "Q5", "Q6"} <= set(load_queries())


def test_every_query_starts_with_a_comment():
    for name, sql in load_queries().items():
        assert sql.startswith(f"-- {name}:")


def test_q1_matches_the_pdf_output(sample_db):
    rows = run_query(sample_db, "Q1")
    assert [tuple(row) for row in rows] == [
        (5, "Email sync failing", "Software", "Critical", "Open", "Dev"),
        (1, "VPN not connecting", "Network", "High", "Open", "Dev"),
        (2, "Laptop battery drains fast", "Hardware", "High", "InProgress", "Asha"),
        (3, "Printer jam on floor 2", "Hardware", "Low", "Open", "Meena"),
    ]


def test_q2_counts_tickets_per_status(sample_db):
    rows = run_query(sample_db, "Q2")
    assert [tuple(row) for row in rows] == [
        ("Open", 3),
        ("InProgress", 1),
        ("Resolved", 2),
    ]


def test_q3_average_resolution_hours_per_category(sample_db):
    rows = run_query(sample_db, "Q3")
    assert [tuple(row) for row in rows] == [("Hardware", 24.0), ("Software", 20.0)]


def test_q4_tickets_without_an_assignee(sample_db):
    rows = run_query(sample_db, "Q4")
    assert [row["ticket_id"] for row in rows] == [3, 5]


def test_q5_tickets_per_agent(sample_db):
    rows = run_query(sample_db, "Q5")
    assert [tuple(row) for row in rows] == [("Kiran", 2), ("Latha", 2)]


def test_q6_departments_with_more_than_one_ticket(sample_db):
    rows = run_query(sample_db, "Q6")
    assert [tuple(row) for row in rows] == [
        ("Engineering", 2),
        ("Finance", 2),
        ("HR", 2),
    ]


def test_no_python_file_builds_sql_with_string_formatting():
    app_folder = Path(__file__).resolve().parents[1] / "app"
    sql_words = r"\b(SELECT|INSERT INTO|UPDATE|DELETE FROM)\b"
    risky = []
    for path in app_folder.rglob("*.py"):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            builds_with_f_string = re.search(
                r"\bf[\"'].*" + sql_words, line, re.IGNORECASE
            )
            builds_with_format = re.search(
                sql_words + r".*(\.format\(|%s|%\()", line, re.IGNORECASE
            )
            if builds_with_f_string or builds_with_format:
                risky.append(f"{path.name}:{number}")
    assert risky == []


# ---------- queries Q7 and Q8 (verified against our own data) ----------


def test_queries_file_has_q7_and_q8():
    assert {"Q7", "Q8"} <= set(load_queries())


def test_q7_returns_tickets_older_than_the_average_open_ticket(sample_db):
    rows = run_query(sample_db, "Q7")
    assert [row["ticket_id"] for row in rows] == [4, 6, 1, 2]


def test_q7_agrees_with_an_independent_python_calculation(sample_db, sample_tickets):
    open_times = [
        t.created_at.timestamp() for t in sample_tickets if t.status == "Open"
    ]
    average = sum(open_times) / len(open_times)
    older = [t for t in sample_tickets if t.created_at.timestamp() < average]
    expected = [t.id for t in sorted(older, key=lambda t: t.created_at)]
    rows = run_query(sample_db, "Q7")
    assert [row["ticket_id"] for row in rows] == expected


def test_q7_is_empty_when_no_ticket_is_open(sample_db):
    sample_db.execute(
        "UPDATE tickets SET status = ? WHERE status = ?", ("Closed", "Open")
    )
    assert run_query(sample_db, "Q7") == []


def test_q8_breaks_ties_by_name(sample_db):
    rows = run_query(sample_db, "Q8")
    assert [tuple(row) for row in rows] == [("Asha", 2), ("Dev", 2), ("Meena", 2)]


def test_q8_ranks_by_count_and_keeps_only_three(sample_db):
    sample_db.execute(
        "INSERT INTO users (id, name, email, password_hash, role, department_id) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (20, "Zoya", "zoya@brightway.example", "fake-hash", "employee", 1),
    )
    insert_ticket(sample_db, requester_id=20)  # Zoya has 1 ticket
    insert_ticket(sample_db, requester_id=3)  # Meena now has 3
    insert_ticket(sample_db, requester_id=3)  # Meena now has 4
    rows = run_query(sample_db, "Q8")
    assert [tuple(row) for row in rows] == [("Meena", 4), ("Asha", 2), ("Dev", 2)]


# ---------- assign_ticket as one transaction (S3, Q9) ----------


def ticket_state(conn, ticket_id):
    """The assignee id and the number of history rows of one ticket."""
    assignee = conn.execute(
        "SELECT assignee_id FROM tickets WHERE id = ?", (ticket_id,)
    ).fetchone()[0]
    history = conn.execute(
        "SELECT COUNT(*) FROM ticket_history WHERE ticket_id = ?", (ticket_id,)
    ).fetchone()[0]
    return assignee, history


def test_queries_file_has_q9_with_the_transaction_steps():
    q9 = load_queries()["Q9"]
    assert "BEGIN" in q9
    assert "COMMIT" in q9


def test_successful_assignment_updates_the_ticket_and_writes_history(sample_db):
    when = datetime(2026, 12, 3, 9, 30)
    history_id = assign_ticket(sample_db, 3, 12, actor_id=12, when=when)

    assert ticket_state(sample_db, 3) == (12, 2)
    row = sample_db.execute(
        "SELECT * FROM ticket_history WHERE id = ?", (history_id,)
    ).fetchone()
    assert row["event"] == "assigned"
    assert row["old_value"] is None
    assert row["new_value"] == "12"
    assert row["actor_id"] == 12
    assert row["created_at"] == "2026-12-03 09:30:00"


def test_reassignment_records_the_old_and_new_agent(sample_db):
    # Kiran (12) to Latha (13), done by the admin (14)
    history_id = assign_ticket(sample_db, 1, 13, actor_id=14)
    row = sample_db.execute(
        "SELECT old_value, new_value FROM ticket_history WHERE id = ?", (history_id,)
    ).fetchone()
    assert (row["old_value"], row["new_value"]) == ("12", "13")


def test_failure_halfway_rolls_back_the_ticket_update(sample_db):
    before = ticket_state(sample_db, 5)  # (None, 1)
    with pytest.raises(sqlite3.IntegrityError):
        # the history row fails because user 999 does not exist, after the UPDATE ran
        assign_ticket(sample_db, 5, 13, actor_id=999)
    assert ticket_state(sample_db, 5) == before
    assert sample_db.in_transaction is False


def test_unknown_ticket_changes_nothing(sample_db):
    with pytest.raises(InvalidTicketError):
        assign_ticket(sample_db, 99, 12, actor_id=12)
    assert sample_db.in_transaction is False


def test_a_user_who_is_not_an_agent_cannot_be_assigned(sample_db):
    before = ticket_state(sample_db, 3)
    with pytest.raises(InvalidTicketError):
        assign_ticket(sample_db, 3, 1, actor_id=14)  # user 1 is Dev, an employee
    assert ticket_state(sample_db, 3) == before


def test_an_unknown_agent_cannot_be_assigned(sample_db):
    with pytest.raises(InvalidTicketError):
        assign_ticket(sample_db, 3, 999, actor_id=14)


def test_assign_refuses_to_start_inside_another_transaction(sample_db):
    sample_db.execute("UPDATE tickets SET title = ? WHERE id = ?", ("Changed", 3))
    with pytest.raises(RuntimeError):
        assign_ticket(sample_db, 3, 12, actor_id=12)
    sample_db.rollback()


def test_the_demo_shows_a_success_and_a_rollback(capsys):
    run_demo()
    output = capsys.readouterr().out
    assert "SUCCESS RUN" in output
    assert "FAILURE RUN" in output
    assert "FOREIGN KEY constraint failed" in output


# ---------- index and query plans (S4, Q10) ----------

INDEX_NAME = "idx_tickets_status_priority"


def index_exists(conn):
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'index' AND name = ?",
        (INDEX_NAME,),
    ).fetchone()
    return row is not None


def test_queries_file_has_q10_with_the_index_and_the_plan():
    q10 = load_queries()["Q10"]
    assert "EXPLAIN QUERY PLAN" in q10
    assert "CREATE INDEX" in q10


def test_the_index_is_not_part_of_the_schema(sample_db):
    assert index_exists(sample_db) is False


def test_plan_before_the_index_scans_the_whole_table(sample_db):
    plan = " ".join(plan_for(sample_db, "Open", "Critical"))
    assert "SCAN" in plan
    assert "USING INDEX" not in plan


def test_plan_after_the_index_searches_with_it(sample_db):
    create_index(sample_db)
    assert index_exists(sample_db) is True
    plan = " ".join(plan_for(sample_db, "Open", "Critical"))
    assert "SEARCH" in plan
    assert INDEX_NAME in plan


def test_the_index_changes_the_speed_not_the_answer(sample_db):
    before = [tuple(row) for row in find_tickets(sample_db, "Open", "High")]
    create_index(sample_db)
    after = [tuple(row) for row in find_tickets(sample_db, "Open", "High")]
    assert before == after == [(1, "VPN not connecting")]


def test_the_index_demo_prints_both_plans(capsys):
    run_index_demo(ticket_count=2000, repeats=5)
    output = capsys.readouterr().out
    assert "BEFORE the index" in output
    assert "AFTER the index" in output
    assert "SCAN" in output
    assert "USING INDEX" in output
