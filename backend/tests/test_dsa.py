from app.dsa.ticket_queue import TicketQueue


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
