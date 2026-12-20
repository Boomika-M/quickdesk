from datetime import datetime, timedelta

import pytest

from app.domain.exceptions import (
    DuplicateTicketError,
    InvalidTicketError,
    InvalidTransitionError,
)
from app.domain.sla import due_time
from app.domain.tickets import Ticket
from app.dsa.audit_trail import AuditEvent, AuditTrail
from app.dsa.category_tree import (
    build_category_tree,
    count_tickets_for_category,
    count_tickets_in_branch,
    find_category,
    print_tree,
    tree_to_dicts,
)
from app.dsa.duplicate_detector import DuplicateDetector, normalise_title
from app.dsa.frequency import count_by_category
from app.dsa.searching import binary_search, compare_searches, linear_search
from app.dsa.sorting import insertion_sort
from app.dsa.ticket_queue import TicketQueue
from app.dsa.undo_stack import (
    Action,
    UndoStack,
    record_assignment,
    record_status_change,
    undo_last,
)


def make_queue(sample_tickets):
    return TicketQueue.from_tickets(sample_tickets)


def test_next_ticket_is_the_critical_one_first(sample_tickets):
    queue = make_queue(sample_tickets)
    assert queue.next_ticket().id == 5


def test_sample_order_matches_the_pdf(sample_tickets):
    queue = make_queue(sample_tickets)
    order = [queue.next_ticket().id for _ in range(4)]
    assert order == [5, 1, 2, 3]
    assert queue.next_ticket() is None


def test_oldest_ticket_comes_first_inside_one_priority(sample_tickets):
    queue = make_queue(sample_tickets)
    queue.next_ticket()  # T5 (Critical) is taken
    assert queue.next_ticket().id == 1  # T1 is older than T2, both High


def test_resolved_tickets_are_not_queued(sample_tickets):
    queue = make_queue(sample_tickets)
    assert len(queue) == 4  # T4 and T6 are Resolved


def test_empty_queue_returns_none():
    queue = TicketQueue()
    assert queue.next_ticket() is None
    assert queue.peek() is None
    assert len(queue) == 0


def test_peek_does_not_remove(sample_tickets):
    queue = make_queue(sample_tickets)
    assert queue.peek().id == 5
    assert queue.peek().id == 5
    assert len(queue) == 4


def test_size_by_priority(sample_tickets):
    queue = make_queue(sample_tickets)
    assert queue.size_by_priority() == {
        "Critical": 1,
        "High": 2,
        "Medium": 0,
        "Low": 1,
    }


def test_a_new_critical_ticket_jumps_ahead_of_waiting_ones(sample_tickets):
    queue = TicketQueue()
    for ticket in (sample_tickets[0], sample_tickets[2]):  # T1 High, T3 Low
        queue.enqueue(ticket)
    queue.enqueue(sample_tickets[4])  # T5 Critical arrives last
    assert queue.next_ticket().id == 5


# ---------- undo stack (D2) ----------
KIRAN = 12


def make_action(number):
    return Action("status", number, "Open", "InProgress")


def test_stack_is_last_in_first_out():
    stack = UndoStack()
    stack.push(make_action(1))
    stack.push(make_action(2))
    assert stack.pop().ticket_id == 2
    assert stack.pop().ticket_id == 1


def test_empty_stack_returns_none():
    stack = UndoStack()
    assert stack.pop() is None
    assert stack.peek() is None
    assert len(stack) == 0


def test_stack_keeps_only_the_last_five():
    stack = UndoStack()
    for number in range(1, 8):
        stack.push(make_action(number))
    assert len(stack) == 5
    assert [action.ticket_id for action in stack.items()] == [3, 4, 5, 6, 7]


def test_pdf_undo_example(sample_tickets):
    ticket5 = sample_tickets[4]  # T5, Open, nobody assigned
    stack = UndoStack()
    record_assignment(stack, ticket5, KIRAN)
    assert [action.kind for action in stack.items()] == ["assign"]
    record_status_change(stack, ticket5, "InProgress")
    assert [action.kind for action in stack.items()] == ["assign", "status"]

    undo_last(stack, {5: ticket5})

    assert ticket5.status == "Open"
    assert ticket5.assignee_id == KIRAN
    assert [action.kind for action in stack.items()] == ["assign"]


def test_undo_of_resolve_restores_status_and_time(sample_tickets):
    ticket2 = sample_tickets[1]  # T2, InProgress
    stack = UndoStack()
    record_status_change(stack, ticket2, "Resolved", when=datetime(2026, 12, 3, 9, 0))
    assert ticket2.resolved_at is not None
    undo_last(stack, {2: ticket2})
    assert ticket2.status == "InProgress"
    assert ticket2.resolved_at is None


def test_undo_of_assignment_restores_the_previous_assignee(sample_tickets):
    ticket1 = sample_tickets[0]  # T1 assigned to Kiran (12)
    stack = UndoStack()
    record_assignment(stack, ticket1, 13)
    undo_last(stack, {1: ticket1})
    assert ticket1.assignee_id == KIRAN


def test_undo_on_an_empty_stack_does_nothing():
    assert undo_last(UndoStack(), {}) is None


def test_two_undos_reverse_actions_in_order(sample_tickets):
    ticket5 = sample_tickets[4]
    stack = UndoStack()
    record_assignment(stack, ticket5, KIRAN)
    record_status_change(stack, ticket5, "InProgress")
    undo_last(stack, {5: ticket5})
    undo_last(stack, {5: ticket5})
    assert ticket5.status == "Open"
    assert ticket5.assignee_id is None
    assert len(stack) == 0


def test_a_rejected_status_change_is_not_recorded(sample_tickets):
    ticket5 = sample_tickets[4]  # Open
    stack = UndoStack()
    with pytest.raises(InvalidTransitionError):
        record_status_change(stack, ticket5, "Resolved")
    assert len(stack) == 0
    assert ticket5.status == "Open"


def test_undo_of_an_unknown_ticket_keeps_the_action():
    stack = UndoStack()
    stack.push(make_action(99))
    with pytest.raises(InvalidTicketError):
        undo_last(stack, {})
    assert len(stack) == 1


def test_action_describes_itself():
    action = Action("assign", 5, None, 12)
    assert action.describe() == "assign T5: None -> 12"


# ---------- duplicate detection (D3) and category counts (D4) ----------
FIRST_TIME = datetime(2026, 12, 1, 9, 0)  # when T1 was created


def detector_with_ticket_one():
    detector = DuplicateDetector()
    detector.register(1, "VPN not connecting", 1, FIRST_TIME)
    return detector


def test_title_is_trimmed_and_lower_cased():
    assert normalise_title("  VPN Not Connecting ") == "vpn not connecting"


def test_first_ticket_is_never_a_duplicate():
    DuplicateDetector().check(1, "VPN not connecting", FIRST_TIME)


def test_pdf_duplicate_example():
    detector = detector_with_ticket_one()
    with pytest.raises(DuplicateTicketError) as error:
        detector.check(1, " VPN not connecting ", FIRST_TIME + timedelta(hours=1))
    assert error.value.original_ticket_id == 1
    assert str(error.value) == "Possible duplicate of ticket 1"


def test_capitals_and_extra_spaces_are_ignored():
    detector = detector_with_ticket_one()
    with pytest.raises(DuplicateTicketError):
        detector.check(1, "  VPN NOT CONNECTING  ", FIRST_TIME + timedelta(hours=2))


def test_another_requester_may_use_the_same_title():
    detector = detector_with_ticket_one()
    detector.check(2, "VPN not connecting", FIRST_TIME + timedelta(hours=1))


def test_a_different_title_is_allowed():
    detector = detector_with_ticket_one()
    detector.check(1, "Printer jam on floor 2", FIRST_TIME + timedelta(hours=1))


def test_just_under_24_hours_is_still_a_duplicate():
    detector = detector_with_ticket_one()
    with pytest.raises(DuplicateTicketError):
        detector.check(
            1, "VPN not connecting", FIRST_TIME + timedelta(hours=23, minutes=59)
        )


def test_exactly_24_hours_later_is_allowed():
    detector = detector_with_ticket_one()
    detector.check(1, "VPN not connecting", FIRST_TIME + timedelta(hours=24))


def test_purge_forgets_old_tickets_only():
    detector = detector_with_ticket_one()
    detector.register(2, "Email sync failing", 5, FIRST_TIME + timedelta(hours=20))
    detector.purge(FIRST_TIME + timedelta(hours=25))
    assert len(detector) == 1


def test_category_counts_match_the_sample_data(sample_tickets):
    assert count_by_category(sample_tickets) == {1: 1, 2: 3, 3: 2}


def test_category_counts_of_nothing_is_empty():
    assert count_by_category([]) == {}


def test_category_counts_need_only_one_pass(sample_tickets):
    assert count_by_category(iter(sample_tickets)) == {1: 1, 2: 3, 3: 2}


# ---------- audit trail as a linked list (D5) ----------
def make_trail_for_ticket_two():
    trail = AuditTrail()
    trail.add_event("Created by Asha")
    trail.add_event("Assigned to Latha")
    trail.add_event("Status Open to InProgress")
    return trail


def test_new_trail_is_empty():
    trail = AuditTrail()
    assert len(trail) == 0
    assert list(trail.events()) == []
    assert trail.latest() is None
    assert trail.timeline_text() == "end"


def test_events_come_out_oldest_first():
    trail = make_trail_for_ticket_two()
    assert list(trail.events()) == [
        "Created by Asha",
        "Assigned to Latha",
        "Status Open to InProgress",
    ]


def test_pdf_timeline_for_ticket_two():
    trail = make_trail_for_ticket_two()
    assert trail.timeline_text() == (
        "Created by Asha -> Assigned to Latha -> Status Open to InProgress -> end"
    )


def test_traverse_prints_the_timeline(capsys):
    make_trail_for_ticket_two().traverse()
    assert capsys.readouterr().out == (
        "Created by Asha -> Assigned to Latha -> Status Open to InProgress -> end\n"
    )


def test_latest_is_the_last_event_added():
    trail = make_trail_for_ticket_two()
    assert trail.latest() == "Status Open to InProgress"
    trail.add_event("Status InProgress to Resolved")
    assert trail.latest() == "Status InProgress to Resolved"


def test_many_events_keep_their_order():
    trail = AuditTrail()
    for number in range(1000):
        trail.add_event(f"event {number}")
    assert len(trail) == 1000
    events = list(trail.events())
    assert events[0] == "event 0"
    assert events[-1] == "event 999"


def test_every_ticket_has_its_own_trail():
    first = AuditTrail()
    second = AuditTrail()
    first.add_event("Created by Dev")
    assert len(second) == 0


def test_trail_can_be_built_from_stored_events():
    trail = AuditTrail.from_events(
        [AuditEvent("Created by Dev", 1), AuditEvent("Assigned to Kiran", 12)]
    )
    assert trail.timeline_text() == "Created by Dev -> Assigned to Kiran -> end"
    assert trail.latest().actor_id == 12


# ---------- binary search and linear search (D6) ----------
SAMPLE_IDS = [1, 2, 3, 4, 5, 6]


def test_binary_search_finds_a_sample_ticket():
    result = binary_search(SAMPLE_IDS, 5)
    assert result.index == 4


def test_binary_search_works_on_ids_with_gaps():
    assert binary_search([3, 8, 15, 22, 40], 22).index == 3


def test_binary_search_returns_minus_one_when_missing():
    assert binary_search(SAMPLE_IDS, 0).index == -1
    assert binary_search(SAMPLE_IDS, 7).index == -1
    assert binary_search([1, 3, 5], 4).index == -1


def test_binary_search_on_an_empty_list():
    result = binary_search([], 1)
    assert result.index == -1
    assert result.comparisons == 0


def test_binary_search_on_one_item():
    assert binary_search([9], 9).index == 0
    assert binary_search([9], 4).index == -1


def test_linear_search_finds_and_misses():
    assert linear_search(SAMPLE_IDS, 3).index == 2
    assert linear_search(SAMPLE_IDS, 99).index == -1


def test_linear_search_does_not_need_a_sorted_list():
    assert linear_search([5, 1, 4], 4).index == 2


def test_both_searches_agree_on_every_id():
    ids = list(range(1, 51))
    for target in range(53):
        assert binary_search(ids, target).index == linear_search(ids, target).index


def test_thousand_ids_need_at_most_ten_binary_comparisons():
    ids = list(range(1, 1001))
    assert linear_search(ids, 1000).comparisons == 1000
    assert binary_search(ids, 1000).comparisons <= 10
    assert binary_search(ids, 1001).comparisons <= 10


def test_comparison_summary_for_a_thousand_ids():
    result = compare_searches(1000)
    assert result["linear_worst"] == 1000
    assert result["binary_worst"] == 10
    assert result["linear_average"] == 500.5
    assert result["binary_average"] < 10


# ---------- insertion sort (D7) ----------
def test_due_time_is_created_time_plus_sla_hours(sample_tickets):
    ticket5 = sample_tickets[4]  # Critical, created Dec 2 08:45, 4 hours
    assert due_time(ticket5) == datetime(2026, 12, 2, 12, 45)
    ticket3 = sample_tickets[2]  # Low, created Dec 2 11:15, 72 hours
    assert due_time(ticket3) == datetime(2026, 12, 5, 11, 15)


def test_insertion_sort_orders_sample_tickets_by_due_time(sample_tickets):
    ordered = insertion_sort(sample_tickets, key=lambda ticket: due_time(ticket))
    assert [ticket.id for ticket in ordered] == [4, 6, 1, 2, 5, 3]


def test_insertion_sort_matches_sorted_with_a_key(sample_tickets):
    ours = insertion_sort(sample_tickets, key=lambda ticket: due_time(ticket))
    python = sorted(sample_tickets, key=lambda ticket: due_time(ticket))
    assert ours == python


def test_insertion_sort_does_not_change_the_original_list(sample_tickets):
    before = list(sample_tickets)
    insertion_sort(sample_tickets, key=lambda ticket: due_time(ticket))
    assert sample_tickets == before


def test_insertion_sort_on_empty_and_single_lists():
    assert insertion_sort([], key=lambda x: x) == []
    assert insertion_sort([7], key=lambda x: x) == [7]


def test_insertion_sort_matches_sorted_on_numbers():
    numbers = [5, 2, 9, 1, 5, 6, 0, -3]
    assert insertion_sort(numbers, key=lambda x: x) == sorted(numbers)


def test_insertion_sort_handles_sorted_and_reversed_input():
    assert insertion_sort([1, 2, 3, 4], key=lambda x: x) == [1, 2, 3, 4]
    assert insertion_sort([4, 3, 2, 1], key=lambda x: x) == [1, 2, 3, 4]


def test_insertion_sort_is_stable():
    items = [("b", 1), ("a", 1), ("c", 0)]
    ordered = insertion_sort(items, key=lambda item: item[1])
    assert ordered == [("c", 0), ("b", 1), ("a", 1)]
    assert ordered == sorted(items, key=lambda item: item[1])


# ---------- recursive category tree (D8) ----------
NETWORK, HARDWARE, SOFTWARE, LAPTOP, BATTERY, PRINTER, OFFICE = range(1, 8)

ROWS = [
    (NETWORK, "Network", None),
    (HARDWARE, "Hardware", None),
    (SOFTWARE, "Software", None),
    (LAPTOP, "Laptop", HARDWARE),
    (BATTERY, "Battery", LAPTOP),
    (PRINTER, "Printer", HARDWARE),
    (OFFICE, "Office", SOFTWARE),
]


def extra_ticket(ticket_id, category_id):
    return Ticket(
        ticket_id=ticket_id,
        title=f"Extra ticket {ticket_id}",
        description="An extra ticket used to test sub-categories.",
        category_id=category_id,
        priority="Medium",
        requester_id=2,
    )


def test_top_level_categories_are_the_roots():
    roots = build_category_tree(ROWS)
    assert [node.name for node in roots] == ["Network", "Hardware", "Software"]


def test_pdf_tree_is_printed_with_indentation(capsys):
    rows = [row for row in ROWS if row[0] != NETWORK]
    print_tree(build_category_tree(rows))
    assert capsys.readouterr().out == (
        "Hardware\n  Laptop\n    Battery\n  Printer\nSoftware\n  Office\n"
    )


def test_tree_with_network_is_printed_too(capsys):
    print_tree(build_category_tree(ROWS))
    assert capsys.readouterr().out.startswith("Network\nHardware\n  Laptop\n")


def test_empty_tree_prints_nothing(capsys):
    print_tree(build_category_tree([]))
    assert capsys.readouterr().out == ""


def test_unknown_parent_is_rejected():
    with pytest.raises(ValueError):
        build_category_tree([(1, "Lost", 99)])


def test_rows_in_any_order_build_the_same_nesting():
    roots = build_category_tree(list(reversed(ROWS)))
    battery = find_category(roots, BATTERY)
    laptop = find_category(roots, LAPTOP)
    assert battery in laptop.children


def test_find_category_looks_deep_and_misses_cleanly():
    roots = build_category_tree(ROWS)
    assert find_category(roots, BATTERY).name == "Battery"
    assert find_category(roots, 999) is None


def test_branch_count_includes_sub_categories(sample_tickets):
    roots = build_category_tree(ROWS)
    tickets = sample_tickets + [
        extra_ticket(7, LAPTOP),
        extra_ticket(8, BATTERY),
    ]
    counts = count_by_category(tickets)
    hardware = find_category(roots, HARDWARE)
    laptop = find_category(roots, LAPTOP)
    battery = find_category(roots, BATTERY)
    assert count_tickets_in_branch(hardware, counts) == 5  # 3 + Laptop 1 + Battery 1
    assert count_tickets_in_branch(laptop, counts) == 2
    assert count_tickets_in_branch(battery, counts) == 1


def test_branch_count_of_sample_categories(sample_tickets):
    roots = build_category_tree(ROWS)
    assert count_tickets_for_category(roots, NETWORK, sample_tickets) == 1
    assert count_tickets_for_category(roots, SOFTWARE, sample_tickets) == 2
    assert count_tickets_for_category(roots, OFFICE, sample_tickets) == 0
    assert count_tickets_for_category(roots, 999, sample_tickets) == 0


def test_tree_becomes_nested_dictionaries():
    rows = [(1, "Hardware", None), (2, "Laptop", 1)]
    assert tree_to_dicts(build_category_tree(rows)) == [
        {
            "id": 1,
            "name": "Hardware",
            "children": [{"id": 2, "name": "Laptop", "children": []}],
        }
    ]
