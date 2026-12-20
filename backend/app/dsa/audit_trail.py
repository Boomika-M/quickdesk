"""Audit trail as a singly linked list (requirement D5)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class AuditEvent:
    """One thing that happened to a ticket."""

    text: str
    actor_id: int | None = None
    created_at: object = None

    def __str__(self):
        return self.text


class Node:
    """One link in the chain: some data and a pointer to the next node."""

    def __init__(self, data):
        self.data = data
        self.next = None


class AuditTrail:
    """The history of one ticket, oldest event first."""

    def __init__(self):
        self._head = None  # first event
        self._tail = None  # last event, kept so adding is quick
        self._size = 0

    @classmethod
    def from_events(cls, events):
        """Build a trail from events that are already oldest first."""
        trail = cls()
        for event in events:
            trail.add_event(event)
        return trail

    def add_event(self, data):
        """Add an event at the end of the chain. O(1) because of the tail pointer."""
        node = Node(data)
        if self._head is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def events(self):
        """Walk the chain from the first node to the last. O(n)."""
        current = self._head
        while current is not None:
            yield current.data
            current = current.next

    def latest(self):
        """The most recent event, or None. O(1)."""
        return None if self._tail is None else self._tail.data

    def timeline_text(self):
        parts = [str(event) for event in self.events()]
        return " -> ".join(parts + ["end"])

    def traverse(self):
        """Print the timeline, for example: Created by Asha -> ... -> end."""
        print(self.timeline_text())

    def __len__(self):
        return self._size
