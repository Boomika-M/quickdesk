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