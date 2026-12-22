-- QuickDesk index (requirement S4, query Q10).
-- Kept apart from schema.sql so we can show the query plan before and after.
-- It helps queries that look tickets up by status and priority, such as the agent queue.
CREATE INDEX idx_tickets_status_priority ON tickets (status, priority);