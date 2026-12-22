import re
import sqlite3
from datetime import datetime
from pathlib import Path

import bcrypt
import pytest

from app.db.assignments import assign_ticket
from app.db.connection import connect, create_schema, load_sample_data
from app.db.demo_index import main as run_index_demo
from app.db.demo_injection import main as run_injection_demo
from app.db.demo_transaction import main as run_demo
from app.db.queries import load_queries, run_query
from app.db.query_plan import create_index, find_tickets, plan_for
from app.db.repository import (
    get_ticket,
    get_user,
    get_user_by_email,
    list_comments,
    list_tickets,
    load_audit_trail,
    load_category_tree,
    load_queue,
    recent_tickets,
    stream_all_tickets,
    user_names,
)
from app.db.writes import (
    insert_category,
    insert_comment,
    set_assignee,
    update_status,
)
from app.db.writes import insert_ticket as save_new_ticket
from app.domain.exceptions import InvalidTicketError
from app.domain.users import Agent
from app.dsa.category_tree import (
    build_category_tree,
    count_tickets_for_category,
    print_tree,
)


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


# ---------- Python data access: users and tickets (S5) ----------


def test_get_user_builds_the_right_class_with_a_working_password(sample_db):
    kiran = get_user(sample_db, 12)
    assert isinstance(kiran, Agent)
    assert kiran.check_password(FAKE_DEMO_PASSWORD) is True
    assert kiran.check_password("wrong-password") is False
    assert kiran.can_do("change_status") is True


def test_get_user_by_email_ignores_capital_letters(sample_db):
    user = get_user_by_email(sample_db, "KIRAN@Brightway.example")
    assert user.name == "Kiran"


def test_unknown_user_is_none(sample_db):
    assert get_user(sample_db, 999) is None
    assert get_user_by_email(sample_db, "nobody@brightway.example") is None


def test_get_ticket_matches_the_python_sample_tickets(sample_db, sample_tickets):
    for expected in sample_tickets:
        ticket = get_ticket(sample_db, expected.id)
        assert ticket.title == expected.title
        assert ticket.priority == expected.priority
        assert ticket.status == expected.status
        assert ticket.assignee_id == expected.assignee_id
        assert ticket.created_at == expected.created_at
        assert ticket.resolved_at == expected.resolved_at


def test_missing_ticket_is_none(sample_db):
    assert get_ticket(sample_db, 99) is None


def ids_of(tickets):
    return [ticket.id for ticket in tickets]


def test_list_without_filters_gives_newest_first(sample_db):
    assert ids_of(list_tickets(sample_db)) == [3, 5, 2, 1, 6, 4]


def test_list_filters_by_status_and_priority(sample_db):
    assert ids_of(list_tickets(sample_db, status="Open")) == [3, 5, 1]
    assert ids_of(list_tickets(sample_db, priority="High")) == [2, 1]
    assert ids_of(list_tickets(sample_db, status="Open", priority="Critical")) == [5]


def test_list_filters_by_requester(sample_db):
    assert ids_of(list_tickets(sample_db, requester_id=2)) == [2, 4]  # Asha's tickets


def test_list_search_ignores_capitals(sample_db):
    assert ids_of(list_tickets(sample_db, search="printer")) == [3]
    assert ids_of(list_tickets(sample_db, search="VPN")) == [1]


def test_search_treats_percent_as_a_normal_character(sample_db):
    insert_ticket(sample_db, title="Disk 100% full")
    found = list_tickets(sample_db, search="%")
    assert [ticket.title for ticket in found] == ["Disk 100% full"]


def test_list_can_sort_oldest_first_or_by_priority(sample_db):
    assert ids_of(list_tickets(sample_db, sort="oldest")) == [4, 6, 1, 2, 5, 3]
    assert ids_of(list_tickets(sample_db, sort="priority")) == [5, 1, 2, 4, 6, 3]


def test_unknown_sort_is_refused(sample_db):
    with pytest.raises(ValueError):
        list_tickets(sample_db, sort="newest; DROP TABLE tickets")


# ---------- SQL injection is harmless (S5) ----------

INJECTION_TEXTS = [
    "'; DROP TABLE tickets; --",
    "' OR '1'='1",
    "x%' UNION SELECT password_hash FROM users --",
]


@pytest.mark.parametrize("attack", INJECTION_TEXTS)
def test_injection_text_in_the_search_box_finds_nothing_and_harms_nothing(
    sample_db, attack
):
    assert list_tickets(sample_db, search=attack) == []
    assert count_rows(sample_db, "tickets") == 6


def test_injection_text_in_a_filter_matches_nothing(sample_db):
    assert list_tickets(sample_db, status="Open' OR '1'='1") == []


def test_injection_text_as_a_login_email_finds_no_user(sample_db):
    assert get_user_by_email(sample_db, "' OR 1=1 --") is None


def test_the_injection_demo_reports_that_everything_is_intact(capsys):
    run_injection_demo()
    output = capsys.readouterr().out
    assert "tickets found: 0" in output
    assert "All tables are intact" in output


# ---------- the Stage 1 and 2 code now reads from the database ----------


def test_stream_all_tickets_reads_the_database_in_batches(sample_db):
    batches = list(stream_all_tickets(sample_db, 4))
    assert [len(batch) for batch in batches] == [4, 2]
    assert [t.id for batch in batches for t in batch] == [1, 2, 3, 4, 5, 6]


def test_queue_built_from_the_database_gives_the_pdf_order(sample_db):
    queue = load_queue(sample_db)
    assert [queue.next_ticket().id for _ in range(4)] == [5, 1, 2, 3]


def test_audit_trail_from_the_database_matches_the_pdf_timeline(sample_db):
    trail = load_audit_trail(sample_db, 2)
    assert trail.timeline_text() == (
        "Created by Asha -> Assigned to Latha -> Status Open to InProgress -> end"
    )


def test_audit_trail_of_an_unknown_ticket_is_empty(sample_db):
    assert load_audit_trail(sample_db, 99).timeline_text() == "end"


def test_category_branch_count_uses_database_tickets(sample_db):
    roots = load_category_tree(sample_db)
    tickets = list_tickets(sample_db)
    assert count_tickets_for_category(roots, 2, tickets) == 3  # Hardware branch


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


# ---------- writes used by the API (each in one transaction) ----------

NEW_TIME = datetime(2026, 12, 3, 9, 12)


def history_count(conn, ticket_id):
    return conn.execute(
        "SELECT COUNT(*) FROM ticket_history WHERE ticket_id = ?", (ticket_id,)
    ).fetchone()[0]


def test_insert_ticket_saves_the_ticket_and_a_created_row(sample_db):
    ticket_id = save_new_ticket(
        sample_db,
        "Keyboard keys stuck",
        "Several keys stick.",
        4,
        "Medium",
        1,
        NEW_TIME,
    )
    assert ticket_id == 7
    ticket = get_ticket(sample_db, 7)
    assert (ticket.status, ticket.priority, ticket.created_at) == (
        "Open",
        "Medium",
        NEW_TIME,
    )
    assert load_audit_trail(sample_db, 7).timeline_text() == "Created by Dev -> end"


def test_insert_ticket_with_unknown_category_saves_nothing(sample_db):
    with pytest.raises(InvalidTicketError, match="category_id 99"):
        save_new_ticket(
            sample_db, "Keyboard keys stuck", "x" * 20, 99, "Low", 1, NEW_TIME
        )
    assert count_rows(sample_db, "tickets") == 6
    assert sample_db.in_transaction is False


def test_update_status_saves_the_status_and_history_together(sample_db):
    update_status(sample_db, 5, 12, "Open", "InProgress", None, NEW_TIME)
    assert get_ticket(sample_db, 5).status == "InProgress"
    assert load_audit_trail(sample_db, 5).timeline_text() == (
        "Created by Dev -> Status Open to InProgress -> end"
    )


def test_update_status_rolls_back_when_the_history_row_fails(sample_db):
    with pytest.raises(sqlite3.IntegrityError):
        update_status(sample_db, 5, 999, "Open", "InProgress", None, NEW_TIME)
    assert get_ticket(sample_db, 5).status == "Open"
    assert history_count(sample_db, 5) == 1


def test_set_assignee_to_nobody_writes_unassigned(sample_db):
    set_assignee(sample_db, 1, None, 12, NEW_TIME)
    assert get_ticket(sample_db, 1).assignee_id is None
    assert load_audit_trail(sample_db, 1).timeline_text() == (
        "Created by Dev -> Assigned to Kiran -> Unassigned -> end"
    )


def test_insert_comment_is_listed_with_the_author_name(sample_db):
    insert_comment(sample_db, 5, 1, "Still failing after a restart.", NEW_TIME)
    comments = list_comments(sample_db, 5)
    assert [(c["author_name"], c["body"]) for c in comments] == [
        ("Dev", "Still failing after a restart.")
    ]


def test_insert_category_refuses_a_repeated_name_and_a_missing_parent(sample_db):
    assert insert_category(sample_db, "Monitor", parent_id=2) == 8
    with pytest.raises(InvalidTicketError, match="already exists"):
        insert_category(sample_db, "monitor")
    with pytest.raises(InvalidTicketError, match="parent_id 50"):
        insert_category(sample_db, "Mouse", parent_id=50)
    assert count_rows(sample_db, "categories") == 8


def test_recent_tickets_and_user_names(sample_db):
    recent = recent_tickets(sample_db, datetime(2026, 12, 2))
    assert [row[0] for row in recent] == [5, 3]
    assert user_names(sample_db)[12] == "Kiran"
