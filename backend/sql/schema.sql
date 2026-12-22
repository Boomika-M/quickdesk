-- QuickDesk schema (requirement S1). Third normal form.
-- Dates are stored as text in the form 'YYYY-MM-DD HH:MM:SS' (SQLite has no date type).

CREATE TABLE departments (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('employee', 'agent', 'admin')),
    department_id INTEGER NOT NULL REFERENCES departments (id)
);

CREATE TABLE categories (
    id        INTEGER PRIMARY KEY,
    name      TEXT NOT NULL UNIQUE,
    parent_id INTEGER REFERENCES categories (id)  -- NULL for top-level categories
);

CREATE TABLE tickets (
    id           INTEGER PRIMARY KEY,
    title        TEXT NOT NULL,
    description  TEXT NOT NULL,
    category_id  INTEGER NOT NULL REFERENCES categories (id),
    priority     TEXT NOT NULL CHECK (priority IN ('Low', 'Medium', 'High', 'Critical')),
    status       TEXT NOT NULL CHECK (status IN ('Open', 'InProgress', 'Resolved', 'Closed')),
    requester_id INTEGER NOT NULL REFERENCES users (id),
    assignee_id  INTEGER REFERENCES users (id),   -- NULL until assigned
    created_at   TEXT NOT NULL,
    resolved_at  TEXT,
    CHECK (resolved_at IS NULL OR resolved_at >= created_at)
);

CREATE TABLE ticket_comments (
    id         INTEGER PRIMARY KEY,
    ticket_id  INTEGER NOT NULL REFERENCES tickets (id),
    author_id  INTEGER NOT NULL REFERENCES users (id),
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE ticket_history (
    id         INTEGER PRIMARY KEY,
    ticket_id  INTEGER NOT NULL REFERENCES tickets (id),
    actor_id   INTEGER NOT NULL REFERENCES users (id),
    event      TEXT NOT NULL,
    old_value  TEXT,
    new_value  TEXT,
    created_at TEXT NOT NULL
);