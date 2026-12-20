"""Linear search and binary search, with comparison counts (requirement D6)."""

from typing import NamedTuple


class SearchResult(NamedTuple):
    index: int  # position in the list, or -1 if the id is not there
    comparisons: int  # how many list items were looked at


def linear_search(ids, ticket_id):
    """Look at the ids one by one. O(n). The list does not need to be sorted."""
    comparisons = 0
    for index, value in enumerate(ids):
        comparisons += 1
        if value == ticket_id:
            return SearchResult(index, comparisons)
    return SearchResult(-1, comparisons)


def binary_search(sorted_ids, ticket_id):
    """Halve the search range each time. O(log n). The list must be sorted."""
    low = 0
    high = len(sorted_ids) - 1
    comparisons = 0
    while low <= high:
        middle = (low + high) // 2
        comparisons += 1
        if sorted_ids[middle] == ticket_id:
            return SearchResult(middle, comparisons)
        if sorted_ids[middle] < ticket_id:
            low = middle + 1
        else:
            high = middle - 1
    return SearchResult(-1, comparisons)


def compare_searches(count=1000):
    """Search every id in 1..count with both methods and add up the work."""
    ids = list(range(1, count + 1))
    linear_total = 0
    binary_total = 0
    binary_worst = 0
    for ticket_id in ids:
        linear_total += linear_search(ids, ticket_id).comparisons
        steps = binary_search(ids, ticket_id).comparisons
        binary_total += steps
        binary_worst = max(binary_worst, steps)
    return {
        "ids": count,
        "linear_worst": linear_search(ids, count).comparisons,
        "binary_worst": binary_worst,
        "linear_average": linear_total / count,
        "binary_average": binary_total / count,
    }


if __name__ == "__main__":
    result = compare_searches(1000)
    print("Searching 1000 sorted ticket ids (every id searched once)")
    print(
        f"Linear search : worst {result['linear_worst']} comparisons, "
        f"average {result['linear_average']:.2f}"
    )
    print(
        f"Binary search : worst {result['binary_worst']} comparisons, "
        f"average {result['binary_average']:.2f}"
    )
