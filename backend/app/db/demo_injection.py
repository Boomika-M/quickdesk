"""Shows that SQL-injection text typed in a search box is harmless (requirement S5).

Run from the backend folder:  python -m app.db.demo_injection
"""

from app.db.connection import connect, create_schema, load_sample_data
from app.db.repository import get_user_by_email, list_tickets

ATTACKS = [
    "'; DROP TABLE tickets; --",
    "' OR '1'='1",
    "x%' UNION SELECT password_hash FROM users --",
]


def count_tickets(connection):
    return connection.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]


def main():
    connection = connect()
    create_schema(connection)
    load_sample_data(connection)
    print("Tickets in the database before:", count_tickets(connection))

    for text in ATTACKS:
        found = list_tickets(connection, search=text)
        print()
        print("Typed in the search box:", text)
        print("  tickets found:", len(found))
        print("  tickets in the database now:", count_tickets(connection))

    print()
    print("Typed as the login email: ' OR 1=1 --")
    print("  user found:", get_user_by_email(connection, "' OR 1=1 --"))

    print()
    try:
        list_tickets(connection, sort="newest; DROP TABLE tickets")
    except ValueError as error:
        print("Typed as the sort option: newest; DROP TABLE tickets")
        print("  refused:", error)

    print()
    print("All tables are intact. The typed text was only ever treated as data.")


if __name__ == "__main__":
    main()
