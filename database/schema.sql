-- SupportIQ database schema (SQLite).
-- Implements the project ERD exactly: same entities, same attributes, same relationships.
-- Foreign keys below are the relationships drawn in the ERD (they are not extra attributes).

-- USER entity
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('customer', 'agent', 'manager'))
);

-- DEPARTMENT entity
CREATE TABLE IF NOT EXISTS departments (
    department_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT NOT NULL UNIQUE
);

-- TICKET entity
-- Creates : USER 1 --- N TICKET           -> tickets.user_id
-- Belongs : DEPARTMENT 1 --- N TICKET     -> tickets.department_id (NULL until routed)
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    department_id INTEGER,
    subject       TEXT NOT NULL,
    description   TEXT NOT NULL,
    channel       TEXT,
    status        TEXT NOT NULL DEFAULT 'Pending',
    created_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

-- PREDICTION entity (it has no direct link to TICKET in the ERD)
CREATE TABLE IF NOT EXISTS predictions (
    prediction_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_type        TEXT,
    predicted_priority TEXT,
    sentiment          TEXT,
    model_version      TEXT,
    confidence         REAL,
    created_at         TEXT DEFAULT CURRENT_TIMESTAMP
);

-- TICKET_HISTORY entity
-- Has       : TICKET 1 --- N TICKET_HISTORY      -> ticket_history.ticket_id
-- Performs  : USER 1 --- N TICKET_HISTORY        -> ticket_history.user_id
-- Generates : PREDICTION 1 --- N TICKET_HISTORY  -> ticket_history.prediction_id
--             (NULL for ordinary status changes)
CREATE TABLE IF NOT EXISTS ticket_history (
    history_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id     INTEGER NOT NULL,
    user_id       INTEGER NOT NULL,
    prediction_id INTEGER,
    old_status    TEXT,
    new_status    TEXT,
    note          TEXT,
    changed_at    TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ticket_id) REFERENCES tickets(ticket_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (prediction_id) REFERENCES predictions(prediction_id)
);

-- Indexes: the ticket list joins the latest prediction per ticket; these keep it fast.
CREATE INDEX IF NOT EXISTS idx_history_ticket_pred ON ticket_history (ticket_id, prediction_id, history_id);
CREATE INDEX IF NOT EXISTS idx_tickets_user ON tickets (user_id);
CREATE INDEX IF NOT EXISTS idx_tickets_created ON tickets (created_at);
