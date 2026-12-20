"""Duplicate ticket detection with a hash map (requirement D3)."""

from datetime import timedelta

from app.domain.exceptions import DuplicateTicketError

WINDOW = timedelta(hours=24)


def normalise_title(title):
    """Trim the spaces and make the title lower case."""
    return title.strip().lower()


class DuplicateDetector:
    """Remembers recent tickets so the same problem is not raised twice."""

    def __init__(self, window=WINDOW):
        self._window = window
        # (requester id, normalised title) -> (ticket id, created time)
        self._seen = {}

    def check(self, requester_id, title, now):
        """Raise DuplicateTicketError if this requester sent this title recently.
        A dictionary lookup, so O(1) on average.
        """
        key = (requester_id, normalise_title(title))
        entry = self._seen.get(key)
        if entry is not None:
            ticket_id, created_at = entry
            if now - created_at < self._window:
                raise DuplicateTicketError(ticket_id)

    def register(self, requester_id, title, ticket_id, created_at):
        """Remember a newly created ticket. O(1) on average."""
        key = (requester_id, normalise_title(title))
        self._seen[key] = (ticket_id, created_at)

    def purge(self, now):
        """Forget tickets older than the window, to keep memory small. O(n)."""
        self._seen = {
            key: (ticket_id, created_at)
            for key, (ticket_id, created_at) in self._seen.items()
            if now - created_at < self._window
        }

    def __len__(self):
        return len(self._seen)
