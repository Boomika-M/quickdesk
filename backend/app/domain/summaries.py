"""Summaries of ticket lists (requirement P8, comprehensions and map/filter)."""

from app.domain.tickets import STATUSES


def count_by_status(tickets):
    """Dictionary comprehension: how many tickets are in each status."""
    return {
        status: sum(1 for ticket in tickets if ticket.status == status)
        for status in STATUSES
    }


def urgent_ticket_ids(tickets):
    """List comprehension: ids of tickets that are High or Critical."""
    return [ticket.id for ticket in tickets if ticket.priority in ("High", "Critical")]


def open_ticket_titles(tickets):
    """filter and map with lambda: titles of tickets that are still Open."""
    open_tickets = filter(lambda ticket: ticket.status == "Open", tickets)
    # Kept as map() on purpose: requirement P8 asks for map/filter with lambda.
    return list(map(lambda ticket: ticket.title, open_tickets))  # noqa: C417
