"""Frequency counting with a dictionary (requirement D4)."""


def count_by_category(tickets):
    """Count tickets per category id in a single pass. O(n) time, O(k) space."""
    counts = {}
    for ticket in tickets:
        counts[ticket.category_id] = counts.get(ticket.category_id, 0) + 1
    return counts
