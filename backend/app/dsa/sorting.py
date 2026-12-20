"""Insertion sort, written by hand (requirement D7)."""


def insertion_sort(items, key):
    """Return a new list sorted by key(item), smallest first.
    Time: O(n squared) in the worst case, O(n) if the list is almost sorted.
    It is stable: items with equal keys keep their original order.
    """
    result = list(items)  # work on a copy, so the caller's list is untouched
    for position in range(1, len(result)):
        current = result[position]
        current_key = key(current)
        spot = position - 1
        # Slide bigger items one step to the right to make room.
        while spot >= 0 and key(result[spot]) > current_key:
            result[spot + 1] = result[spot]
            spot -= 1
        result[spot + 1] = current
    return result
