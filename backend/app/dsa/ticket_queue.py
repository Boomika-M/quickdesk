"""Ticket queue: one queue per priority (requirement D1)."""

from collections import deque

from app.domain.tickets import PRIORITIES

# Critical first, then High, Medium, Low.
SERVING_ORDER = tuple(reversed(PRIORITIES))
# Only tickets that still need work wait in the queue.
QUEUED_STATUSES = ("Open", "InProgress")


class TicketQueue:
    """Hands out the oldest ticket from the highest non-empty priority."""

    def __init__(self):
        self._queues = {priority: deque() for priority in SERVING_ORDER}

    @classmethod
    def from_tickets(cls, tickets):
        """Build a queue from tickets given oldest first (ORDER BY created_at)."""
        queue = cls()
        for ticket in tickets:
            if ticket.status in QUEUED_STATUSES:
                queue.enqueue(ticket)
        return queue

    def enqueue(self, ticket):
        """Add a ticket at the back of its priority queue. O(1)."""
        self._queues[ticket.priority].append(ticket)

    def next_ticket(self):
        """Remove and return the next ticket, or None if nothing is waiting.
        Looks at the 4 priority queues in order, so the work is at most 4
        steps whatever the number of tickets: O(1) in the number of tickets.
        """
        for priority in SERVING_ORDER:
            queue = self._queues[priority]
            if queue:
                return queue.popleft()
        return None

    def peek(self):
        """Return the next ticket without removing it, or None."""
        for priority in SERVING_ORDER:
            queue = self._queues[priority]
            if queue:
                return queue[0]
        return None

    def size_by_priority(self):
        return {priority: len(self._queues[priority]) for priority in SERVING_ORDER}

    def __len__(self):
        return sum(len(queue) for queue in self._queues.values())
