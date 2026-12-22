-- QuickDesk sample data (synthetic only). Matches Section 6.1 of the project PDF.
-- Every sample user has the same FAKE demo password (see README). The value below
-- is only its bcrypt hash, not the password.

INSERT INTO departments (id, name) VALUES
    (1, 'Engineering'),
    (2, 'Finance'),
    (3, 'HR'),
    (4, 'IT');

INSERT INTO users (id, name, email, password_hash, role, department_id) VALUES
    (1,  'Dev',   'dev@brightway.example',   '$2b$12$16t0ZOifSj3aeW190pUwKeRDM7XGlDSIBWKlyPstPMB0neZbx5E/y', 'employee', 1),
    (2,  'Asha',  'asha@brightway.example',  '$2b$12$16t0ZOifSj3aeW190pUwKeRDM7XGlDSIBWKlyPstPMB0neZbx5E/y', 'employee', 2),
    (3,  'Meena', 'meena@brightway.example', '$2b$12$16t0ZOifSj3aeW190pUwKeRDM7XGlDSIBWKlyPstPMB0neZbx5E/y', 'employee', 3),
    (12, 'Kiran', 'kiran@brightway.example', '$2b$12$16t0ZOifSj3aeW190pUwKeRDM7XGlDSIBWKlyPstPMB0neZbx5E/y', 'agent',    4),
    (13, 'Latha', 'latha@brightway.example', '$2b$12$16t0ZOifSj3aeW190pUwKeRDM7XGlDSIBWKlyPstPMB0neZbx5E/y', 'agent',    4),
    (14, 'Nisha', 'nisha@brightway.example', '$2b$12$16t0ZOifSj3aeW190pUwKeRDM7XGlDSIBWKlyPstPMB0neZbx5E/y', 'admin',    4);

-- Top-level categories first, then sub-categories under them (the tree from D8).
INSERT INTO categories (id, name, parent_id) VALUES
    (1, 'Network',  NULL),
    (2, 'Hardware', NULL),
    (3, 'Software', NULL),
    (4, 'Laptop',   2),
    (5, 'Battery',  4),
    (6, 'Printer',  2),
    (7, 'Office',   3);

-- The six sample tickets. Hardware, Software and Network are used directly,
-- so that query Q3 gives Hardware 24.0 and Software 20.0.
INSERT INTO tickets
    (id, title, description, category_id, priority, status,
     requester_id, assignee_id, created_at, resolved_at)
VALUES
    (1, 'VPN not connecting', 'The VPN client fails to connect from home.',
     1, 'High', 'Open', 1, 12, '2026-12-01 09:00:00', NULL),
    (2, 'Laptop battery drains fast', 'The battery drops to zero within one hour.',
     2, 'High', 'InProgress', 2, 13, '2026-12-01 10:30:00', NULL),
    (3, 'Printer jam on floor 2', 'The floor 2 printer jams on every large print job.',
     2, 'Low', 'Open', 3, NULL, '2026-12-02 11:15:00', NULL),
    (4, 'Cannot open Excel files', 'Excel shows an error whenever a workbook is opened.',
     3, 'Medium', 'Resolved', 2, 12, '2026-11-28 14:00:00', '2026-11-29 10:00:00'),
    (5, 'Email sync failing', 'New email does not arrive on the phone or laptop.',
     3, 'Critical', 'Open', 1, NULL, '2026-12-02 08:45:00', NULL),
    (6, 'Monitor flickering', 'The second monitor flickers every few seconds.',
     2, 'Medium', 'Resolved', 3, 13, '2026-11-30 09:00:00', '2026-12-01 09:00:00');

-- History: what happened to each ticket, oldest first.
-- event is 'created', 'assigned' (new_value = agent id) or 'status' (old and new status).
INSERT INTO ticket_history
    (ticket_id, actor_id, event, old_value, new_value, created_at)
VALUES
    (1, 1,  'created',  NULL,         NULL,         '2026-12-01 09:00:00'),
    (1, 12, 'assigned', NULL,         '12',         '2026-12-01 09:05:00'),
    (2, 2,  'created',  NULL,         NULL,         '2026-12-01 10:30:00'),
    (2, 13, 'assigned', NULL,         '13',         '2026-12-01 10:40:00'),
    (2, 13, 'status',   'Open',       'InProgress', '2026-12-01 10:45:00'),
    (3, 3,  'created',  NULL,         NULL,         '2026-12-02 11:15:00'),
    (4, 2,  'created',  NULL,         NULL,         '2026-11-28 14:00:00'),
    (4, 12, 'assigned', NULL,         '12',         '2026-11-28 14:10:00'),
    (4, 12, 'status',   'Open',       'InProgress', '2026-11-28 14:15:00'),
    (4, 12, 'status',   'InProgress', 'Resolved',   '2026-11-29 10:00:00'),
    (5, 1,  'created',  NULL,         NULL,         '2026-12-02 08:45:00'),
    (6, 3,  'created',  NULL,         NULL,         '2026-11-30 09:00:00'),
    (6, 13, 'assigned', NULL,         '13',         '2026-11-30 09:10:00'),
    (6, 13, 'status',   'Open',       'InProgress', '2026-11-30 09:15:00'),
    (6, 13, 'status',   'InProgress', 'Resolved',   '2026-12-01 09:00:00');

INSERT INTO ticket_comments (ticket_id, author_id, body, created_at) VALUES
    (1, 12, 'Please restart the VPN client and try again.',      '2026-12-01 09:20:00'),
    (2, 13, 'Checking the battery health report now.',           '2026-12-01 10:50:00'),
    (4, 2,  'The file opens now, thank you.',                    '2026-11-29 10:05:00');