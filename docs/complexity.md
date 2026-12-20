# Complexity Table

n = number of items, k = number of categories, d = depth of the category tree, P = 4 priority levels.

| Structure                                              | Operation                        | Time                                                  | Space                                      |
| ------------------------------------------------------ | -------------------------------- | ----------------------------------------------------- | ------------------------------------------ |
| Priority queues (D1, one deque per priority)           | enqueue                          | O(1)                                                  | O(n) in total                              |
| Priority queues (D1)                                   | next_ticket (dequeue)            | O(P) = O(1), at most 4 queues checked                 | -                                          |
| Priority queues (D1)                                   | peek                             | O(1)                                                  | -                                          |
| Undo stack (D2, keeps last 5)                          | push                             | O(1), the oldest of 5 is dropped                      | O(5) = O(1)                                |
| Undo stack (D2)                                        | pop, peek                        | O(1)                                                  | -                                          |
| Duplicate map (D3, dictionary)                         | check, register                  | O(1) on average                                       | O(n)                                       |
| Duplicate map (D3)                                     | purge old entries                | O(n)                                                  | -                                          |
| Category counts (D4, dictionary)                       | count in one pass                | O(n)                                                  | O(k)                                       |
| Audit trail (D5, singly linked list with tail pointer) | add_event                        | O(1)                                                  | O(n)                                       |
| Audit trail (D5)                                       | traverse, events                 | O(n)                                                  | -                                          |
| Audit trail (D5)                                       | latest                           | O(1)                                                  | -                                          |
| Linear search (D6)                                     | search                           | O(n)                                                  | O(1)                                       |
| Binary search (D6, sorted list)                        | search                           | O(log n)                                              | O(1)                                       |
| Insertion sort (D7)                                    | sort                             | O(n squared) worst and average, O(n) if almost sorted | O(1) extra, plus a copy of n               |
| Python sorted() (compared in tests)                    | sort                             | O(n log n)                                            | O(n)                                       |
| Category tree (D8)                                     | build, print, find, count branch | O(n)                                                  | O(n) for the tree, O(d) for the call stack |
| Batch generator (P8)                                   | one batch                        | O(batch size)                                         | O(batch size)                              |

## Measured: linear search against binary search on 1,000 ids (D6)

Every id from 1 to 1000 was searched once with each method.

| Method        | Worst case       | Average |
| ------------- | ---------------- | ------- |
| Linear search | 1000 comparisons | 500.50  |
| Binary search | 10 comparisons   | 8.99    |

## Answers to likely questions

- next_ticket() looks at the 4 priority queues in order and removes from the front of the first non-empty one. The work depends on the 4 priority levels, not on the number of tickets, so it stays O(1) even with 1 million tickets.
- Without the tail pointer, add_event on the linked list would be O(n), because it would have to walk to the end every time.
- Binary search needs a sorted list. Ticket ids grow with every new ticket, so appending keeps the list sorted.

## Design trade-off: arrival order in the queue (D1)

The queue serves tickets of one priority in the order they arrived, not by created time. This keeps enqueue and next_ticket both O(1). The price is that a reopened ticket (Resolved back to Open) goes to the back of its line even though it is old. I accepted this because reopening is rare and a simple, fast queue is easier to explain and test.

## Assumption: due time (D7)

The project document does not define "due time". I defined it as created time plus SLA hours by priority: Critical 4, High 8, Medium 24, Low 72. The hours are my own choice.
