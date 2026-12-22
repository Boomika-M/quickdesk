"""Shows the query plan before and after the index (requirement S4, query Q10).
Run from the backend folder:  python -m app.db.demo_index
"""

import random
import time

from app.db.connection import connect, create_schema, load_sample_data
from app.db.query_plan import create_index, find_tickets, plan_for

PRIORITIES = ("Low", "Medium", "High", "Critical")
# A mature help desk: most tickets are long closed, only a few are still open.
STATUSES = ("Closed", "Resolved", "InProgress", "Open")
STATUS_WEIGHTS = (0.93, 0.05, 0.01, 0.01)


def add_many_tickets(connection, count):
    """Add synthetic tickets so the difference is big enough to measure."""
    chooser = random.Random(42)  # fixed seed: the same data on every run
    rows = [
        (
            f"Synthetic ticket {number}",
            "A made-up ticket used to measure query speed.",
            1,
            chooser.choice(PRIORITIES),
            chooser.choices(STATUSES, STATUS_WEIGHTS)[0],
            1,
            "2026-12-01 09:00:00",
        )
        for number in range(count)
    ]
    connection.executemany(
        "INSERT INTO tickets "
        "(title, description, category_id, priority, status, requester_id, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    connection.commit()


def time_lookups(connection, repeats):
    start = time.perf_counter()
    for _ in range(repeats):
        find_tickets(connection, "Open", "Critical")
    return time.perf_counter() - start


def main(ticket_count=50000, repeats=200):
    connection = connect()
    create_schema(connection)
    load_sample_data(connection)
    add_many_tickets(connection, ticket_count)

    print(
        f"Query: tickets where status = 'Open' and priority = 'Critical' "
        f"({ticket_count} tickets)"
    )

    print()
    print("BEFORE the index:")
    for line in plan_for(connection, "Open", "Critical"):
        print("  ", line)
    before = time_lookups(connection, repeats)

    create_index(connection)

    print("AFTER the index:")
    for line in plan_for(connection, "Open", "Critical"):
        print("  ", line)
    after = time_lookups(connection, repeats)

    print()
    print(f"Time for {repeats} lookups: before {before:.3f} s, after {after:.3f} s")
    print(f"The indexed lookup was about {before / after:.0f} times faster.")


if __name__ == "__main__":
    main()
