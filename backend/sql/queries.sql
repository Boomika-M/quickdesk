-- QuickDesk queries (requirement S2). Each query starts with a "-- Qn:" comment line.
-- Expected results are from Sections 5.2 and 6 of the project PDF.

-- Q1: Open and in-progress tickets with requester and category, most urgent first.
-- Priority is sorted by a CASE, because the words Critical/High/Medium/Low do not
-- sort alphabetically in the right order. Ties are broken by created time.
SELECT t.id AS ticket_id,
       t.title,
       c.name AS category,
       t.priority,
       t.status,
       u.name AS requester
FROM tickets t
JOIN categories c ON c.id = t.category_id
JOIN users u ON u.id = t.requester_id
WHERE t.status IN ('Open', 'InProgress')
ORDER BY CASE t.priority
             WHEN 'Critical' THEN 1
             WHEN 'High' THEN 2
             WHEN 'Medium' THEN 3
             ELSE 4
         END,
         t.created_at;

-- Q2: Number of tickets per status.
SELECT status, COUNT(*) AS ticket_count
FROM tickets
GROUP BY status
ORDER BY CASE status
             WHEN 'Open' THEN 1
             WHEN 'InProgress' THEN 2
             WHEN 'Resolved' THEN 3
             ELSE 4
         END;

-- Q3: Average resolution time in hours per category, for tickets that were resolved.
-- julianday() turns a date into a number of days, so the difference times 24 is hours.
SELECT c.name AS category,
       ROUND(AVG((julianday(t.resolved_at) - julianday(t.created_at)) * 24), 1)
           AS avg_hours
FROM tickets t
JOIN categories c ON c.id = t.category_id
WHERE t.resolved_at IS NOT NULL
GROUP BY c.id, c.name
ORDER BY c.name;

-- Q4: Tickets with no assignee. The LEFT JOIN keeps every ticket; where there is no
-- matching agent, the agent columns are NULL, and we keep exactly those rows.
SELECT t.id AS ticket_id, t.title, t.priority, t.status
FROM tickets t
LEFT JOIN users a ON a.id = t.assignee_id
WHERE a.id IS NULL
ORDER BY t.id;

-- Q5: Number of tickets assigned to each agent. The LEFT JOIN also lists an agent
-- who has no tickets yet (count 0).
SELECT u.name AS agent, COUNT(t.id) AS ticket_count
FROM users u
LEFT JOIN tickets t ON t.assignee_id = u.id
WHERE u.role = 'agent'
GROUP BY u.id, u.name
ORDER BY u.name;

-- Q6: Departments that raised more than one ticket. A ticket belongs to the
-- department of its requester. HAVING filters groups after they are counted.
SELECT d.name AS department, COUNT(t.id) AS ticket_count
FROM tickets t
JOIN users u ON u.id = t.requester_id
JOIN departments d ON d.id = u.department_id
GROUP BY d.id, d.name
HAVING COUNT(t.id) > 1
ORDER BY ticket_count DESC, d.name;

-- Q7: Tickets older than the average age of the open tickets (uses a subquery).
-- A ticket's age is "now minus created time", so being older than the average age
-- is the same as being created before the average created time. No need for "now".
-- Open means status 'Open'. The inner SELECT is the subquery.
SELECT t.id AS ticket_id, t.title, t.status, t.created_at
FROM tickets t
WHERE julianday(t.created_at) < (
    SELECT AVG(julianday(o.created_at))
    FROM tickets o
    WHERE o.status = 'Open'
)
ORDER BY t.created_at;

-- Q8: Top 3 requesters by number of tickets. When counts are equal, the name decides,
-- so the answer is always the same. LIMIT keeps the first three rows.
SELECT u.name AS requester, COUNT(t.id) AS ticket_count
FROM users u
JOIN tickets t ON t.requester_id = u.id
GROUP BY u.id, u.name
ORDER BY ticket_count DESC, u.name
LIMIT 3;

-- Q9: Assign a ticket in ONE transaction. The Python version is assign_ticket() in
-- app/db/assignments.py. The update and the history row succeed together, or neither
-- stays in the database: on any error the Python code runs ROLLBACK instead of COMMIT.
BEGIN IMMEDIATE;
UPDATE tickets SET assignee_id = ? WHERE id = ?;
INSERT INTO ticket_history (ticket_id, actor_id, event, old_value, new_value, created_at)
VALUES (?, ?, 'assigned', ?, ?, ?);
COMMIT;

-- Q10: Index on tickets(status, priority), with the query plan before and after.
-- The index is created by sql/index.sql. EXPLAIN QUERY PLAN shows how SQLite will run
-- a query. Before the index it reads every row ("SCAN"). After it, it jumps straight
-- to the matching rows ("SEARCH ... USING INDEX"). app/db/demo_index.py prints both.
EXPLAIN QUERY PLAN
SELECT id, title FROM tickets WHERE status = ? AND priority = ?;
CREATE INDEX idx_tickets_status_priority ON tickets (status, priority);