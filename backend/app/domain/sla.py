"""Service level (SLA) due times (used by requirement D7)."""

from datetime import timedelta

# How many hours an agent has for a ticket of each priority.
SLA_HOURS = {"Critical": 4, "High": 8, "Medium": 24, "Low": 72}


def due_time(ticket):
    """The time a ticket should be dealt with: created time plus its SLA hours."""
    return ticket.created_at + timedelta(hours=SLA_HOURS[ticket.priority])
