"""
Agent Service - SupportIQ

Handles the business logic for the Agent Module, including:
- Accessing assigned tickets
- Checking agent permissions
- Viewing ticket details and statistics
- Updating ticket status
- Adding resolution notes
- Recording ticket activity

Database and authentication integration should follow the
shared project implementation.

Demo data is used for local testing only and is stored
separately from the main project database.

"""
from __future__ import annotations

import csv
import os
import random
import re
import sqlite3
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

# =============================================================================
# 1. CONFIG & ADAPTERS
# =============================================================================
PROJECT_ROOT = Path(__file__).resolve().parents[1]


DB_PATH = os.environ.get("SUPPORTIQ_DB_PATH", str(PROJECT_ROOT / "data" / "supportiq.db"))


DEMO_DB_PATH = os.environ.get("SUPPORTIQ_DEMO_DB_PATH", str(PROJECT_ROOT / "data" / "supportiq_agent_demo.db"))


DATASET_PATH = os.environ.get("SUPPORTIQ_DATASET_PATH", str(PROJECT_ROOT / "data" / "cleaned_dataset.csv"))

STATUSES = ["Pending", "In Progress", "Resolved"]
ASSIGNMENT_AWAITING = "Awaiting Response"
ASSIGNMENT_ACCEPTED = "Accepted"
ASSIGNMENT_REJECTED = "Rejected"


def is_demo_mode() -> bool:
    return os.environ.get("SUPPORTIQ_AGENT_DEMO", "0") == "1"


def _get_connection() -> sqlite3.Connection:
    """
    ADAPTER -> Person 1: replace the body with their shared connection helper,
    e.g.  `from database.db import get_connection; return get_connection()`.
    The connection must use sqlite3.Row as row_factory.
    """
    path = DEMO_DB_PATH if is_demo_mode() else DB_PATH
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def _transaction():
    """Opens a connection, commits on success, rolls back on any error."""
    conn = _get_connection()
    try:
        with conn:  # commit / rollback
            yield conn
    finally:
        conn.close()


@contextmanager
def _read():
    conn = _get_connection()
    try:
        yield conn
    finally:
        conn.close()


# =============================================================================
# 2. SCHEMA CONTRACT  
# =============================================================================
REQUIRED_SCHEMA: dict[str, list[str]] = {
    "users": ["id", "name", "email", "role"],  # role: 'agent' | 'customer' | 'manager'
    "tickets": [
        "id", "customer_id", "subject", "description", "category", "priority",
        "status", "assigned_agent_id", "resolution_notes", "sentiment",
        "created_at", "updated_at",
    ],
    "ticket_history": [
        "id", "ticket_id", "actor_id", "action", "old_value", "new_value", "note", "created_at",
    ],
}



class AgentServiceError(Exception):
    """Base class for all errors raised to the UI."""


class PermissionDenied(AgentServiceError):
    pass


class TicketNotFound(AgentServiceError):
    pass


class ValidationError(AgentServiceError):
    pass


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}


def verify_schema() -> list[str]:
    """Returns a list of human-readable problems; empty list == schema is compatible."""
    problems: list[str] = []
    with _read() as conn:
        for table, cols in REQUIRED_SCHEMA.items():
            existing = _table_columns(conn, table)
            if not existing:
                problems.append(f"Missing table `{table}`")
                continue
            missing = [c for c in cols if c not in existing]
            if missing:
                problems.append(f"Table `{table}` is missing columns: {', '.join(missing)}")
    return problems


def supports_assignment_workflow() -> bool:
    with _read() as conn:
        return "assignment_status" in _table_columns(conn, "tickets")


def _select_cols(conn, cols: Iterable[str], alias: str = "t") -> str:
    """Selects a column if it exists, otherwise NULL (keeps optional columns safe)."""
    existing = _table_columns(conn, "tickets")
    return ", ".join(f"{alias}.{c}" if c in existing else f"NULL AS {c}" for c in cols)


# =============================================================================
# 3. PERMISSIONS  (backend enforcement)
# =============================================================================
_permission_checker: Optional[Callable[[sqlite3.Connection, int, sqlite3.Row], bool]] = None


def set_permission_checker(fn: Callable[[sqlite3.Connection, int, sqlite3.Row], bool]) -> None:
    """
    ADAPTER -> Person 1: call once at startup to plug in the project-wide rule
    `fn(conn, agent_id, ticket_row) -> bool`. Default rule: ticket is assigned to this agent.
    """
    global _permission_checker
    _permission_checker = fn


def _default_can_access(conn, agent_id: int, ticket: sqlite3.Row) -> bool:
    return ticket["assigned_agent_id"] is not None and int(ticket["assigned_agent_id"]) == int(agent_id)


def _require_agent(conn, agent_id) -> sqlite3.Row:
    if agent_id is None:
        raise PermissionDenied("Not authenticated.")
    user = conn.execute("SELECT id, name, email, role FROM users WHERE id = ?", (agent_id,)).fetchone()
    if user is None or str(user["role"]).lower() != "agent":
        raise PermissionDenied("Only agents can use the Agent Module.")
    return user


def _load_authorized_ticket(conn, agent_id: int, ticket_id: int) -> sqlite3.Row:
    _require_agent(conn, agent_id)
    ticket = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    if ticket is None:
        raise TicketNotFound(f"Ticket #{ticket_id} was not found.")
    if not (_permission_checker or _default_can_access)(conn, agent_id, ticket):
        raise PermissionDenied(f"You are not authorized to access ticket #{ticket_id}.")
    return ticket


# =============================================================================
# helpers
# =============================================================================
def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _canon_status(value: Optional[str]) -> str:
    v = re.sub(r"[\s_-]+", " ", str(value or "").strip()).lower()
    for s in STATUSES:
        if s.lower() == v:
            return s
    raise ValidationError(f"Invalid status '{value}'. Allowed: {', '.join(STATUSES)}.")


def _status_or_raw(value: Optional[str]) -> str:
    try:
        return _canon_status(value)
    except ValidationError:
        return str(value or "")


def _like(term: str) -> str:
    return "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


def _clean_text(value: Optional[str], field: str, required: bool = False, max_len: int = 5000) -> Optional[str]:
    text = (value or "").strip()
    if required and not text:
        raise ValidationError(f"{field} is required.")
    if len(text) > max_len:
        raise ValidationError(f"{field} is too long (max {max_len} characters).")
    return text or None


def log_ticket_event(conn, ticket_id: int, actor_id: Optional[int], action: str,
                     old_value: Optional[str] = None, new_value: Optional[str] = None,
                     note: Optional[str] = None) -> None:
    """
    Public so Person 1 / Person 5 can write to the SAME history table
    (e.g. action='assignment' when a manager assigns a ticket).
    Must be called inside the caller's transaction.
    Actions used here: status_change, resolution_note, assignment_accepted, assignment_rejected.
    """
    conn.execute(
        "INSERT INTO ticket_history (ticket_id, actor_id, action, old_value, new_value, note, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (ticket_id, actor_id, action, old_value, new_value, note, _now()),
    )


def _ensure_accepted(ticket: sqlite3.Row) -> None:
    keys = ticket.keys()
    if "assignment_status" in keys and str(ticket["assignment_status"] or "").lower() == ASSIGNMENT_AWAITING.lower():
        raise ValidationError("Accept this assignment before working on the ticket.")


# =============================================================================
# 4. PUBLIC API
# =============================================================================
def get_filter_options(agent_id: int) -> dict[str, list[str]]:
    """Distinct values present in THIS agent's tickets, for the filter widgets."""
    with _read() as conn:
        _require_agent(conn, agent_id)
        rows = conn.execute(
            "SELECT DISTINCT category, priority FROM tickets WHERE assigned_agent_id = ?", (agent_id,)
        ).fetchall()
    cats = sorted({r["category"] for r in rows if r["category"]})
    pri_rank = {"critical": 0, "urgent": 0, "high": 1, "medium": 2, "low": 3}
    pris = sorted({r["priority"] for r in rows if r["priority"]}, key=lambda p: pri_rank.get(p.lower(), 9))
    return {"statuses": list(STATUSES), "priorities": pris, "categories": cats}


def list_agent_tickets(agent_id: int, search: Optional[str] = None,
                       statuses: Optional[list[str]] = None,
                       priorities: Optional[list[str]] = None,
                       categories: Optional[list[str]] = None,
                       limit: int = 500, offset: int = 0) -> list[dict[str, Any]]:
    """
    Tickets assigned to `agent_id` (and ONLY those).
    search: numeric / '#123' -> ticket id match; any words -> every word must appear in
            subject, description or customer name (case-insensitive).
    """
    cols = ["id", "subject", "category", "priority", "status", "sentiment", "ticket_type",
            "assignment_status", "created_at", "updated_at"]
    with _read() as conn:
        _require_agent(conn, agent_id)
        sql = (f"SELECT {_select_cols(conn, cols)}, u.name AS customer_name "
               "FROM tickets t LEFT JOIN users u ON u.id = t.customer_id "
               "WHERE t.assigned_agent_id = ?")
        params: list[Any] = [agent_id]

        if search and search.strip():
            q = search.strip()
            id_match = re.fullmatch(r"#?\s*(\d+)", q)
            terms = []
            for word in q.split():
                terms.append("(t.subject LIKE ? ESCAPE '\\' OR t.description LIKE ? ESCAPE '\\' "
                             "OR u.name LIKE ? ESCAPE '\\')")
                params += [_like(word)] * 3
            kw = " AND ".join(terms)
            if id_match:
                sql += f" AND (t.id = ? OR ({kw}))"
                params.insert(1, int(id_match.group(1)))
            else:
                sql += f" AND ({kw})"

        for column, values in (("t.status", statuses), ("t.priority", priorities), ("t.category", categories)):
            if values:
                sql += f" AND LOWER({column}) IN ({','.join('?' * len(values))})"
                params += [str(v).lower() for v in values]

        sql += (" ORDER BY CASE LOWER(t.priority) WHEN 'critical' THEN 0 WHEN 'urgent' THEN 0 "
                "WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 ELSE 4 END, "
                "t.updated_at DESC LIMIT ? OFFSET ?")
        params += [max(1, min(int(limit), 2000)), max(0, int(offset))]
        return [dict(r) for r in conn.execute(sql, params)]


def get_agent_dashboard_stats(agent_id: int) -> dict[str, Any]:
    """Counts and statistics for the dashboard (only this agent's tickets)."""
    with _read() as conn:
        _require_agent(conn, agent_id)
        cols = ["status", "priority", "category", "sentiment", "assignment_status"]
        rows = conn.execute(
            f"SELECT {_select_cols(conn, cols)} FROM tickets t WHERE t.assigned_agent_id = ?", (agent_id,)
        ).fetchall()

        by_status = Counter({s: 0 for s in STATUSES})
        for r in rows:
            by_status[_status_or_raw(r["status"])] += 1
        total = len(rows)

        def tally(key: str) -> dict[str, int]:
            return dict(Counter((r[key] or "Unknown").title() if key != "category" else (r[key] or "Unknown")
                                for r in rows).most_common())

        open_high = sum(1 for r in rows if str(r["priority"] or "").lower() in ("high", "critical", "urgent")
                        and _status_or_raw(r["status"]) != "Resolved")
        awaiting = sum(1 for r in rows if str(r["assignment_status"] or "").lower() == ASSIGNMENT_AWAITING.lower())

        durations = []
        for r in conn.execute(
            "SELECT t.created_at AS created, MAX(h.created_at) AS resolved FROM tickets t "
            "JOIN ticket_history h ON h.ticket_id = t.id AND h.action = 'status_change' "
            "AND LOWER(h.new_value) = 'resolved' "
            "WHERE t.assigned_agent_id = ? AND LOWER(t.status) = 'resolved' GROUP BY t.id", (agent_id,)):
            try:
                fmt = "%Y-%m-%d %H:%M:%S"
                delta = datetime.strptime(r["resolved"][:19], fmt) - datetime.strptime(r["created"][:19], fmt)
                durations.append(delta.total_seconds() / 3600)
            except (TypeError, ValueError):
                continue

        recent = conn.execute(
            "SELECT h.ticket_id, h.action, h.old_value, h.new_value, h.created_at, u.name AS actor_name "
            "FROM ticket_history h JOIN tickets t ON t.id = h.ticket_id "
            "LEFT JOIN users u ON u.id = h.actor_id WHERE t.assigned_agent_id = ? "
            "ORDER BY h.created_at DESC, h.id DESC LIMIT 8", (agent_id,)).fetchall()

    return {
        "total": total,
        "pending": by_status["Pending"],
        "in_progress": by_status["In Progress"],
        "resolved": by_status["Resolved"],
        "awaiting_response": awaiting,
        "open_high_priority": open_high,
        "resolution_rate": round(100 * by_status["Resolved"] / total, 1) if total else 0.0,
        "avg_resolution_hours": round(sum(durations) / len(durations), 1) if durations else None,
        "by_status": dict(by_status),
        "by_priority": tally("priority"),
        "by_category": tally("category"),
        "by_sentiment": tally("sentiment"),
        "recent_activity": [dict(r) for r in recent],
    }


def get_ai_prediction(ticket_id: int) -> Optional[dict[str, Any]]:
    """
    ADAPTER -> Person 3: latest prediction row for a ticket, or None if the table/row doesn't exist.
    Expected table `ai_predictions` (see REQUIRED_SCHEMA notes). Authorization is checked by the caller.
    """
    with _read() as conn:
        if not _table_columns(conn, "ai_predictions"):
            return None
        row = conn.execute("SELECT * FROM ai_predictions WHERE ticket_id = ? ORDER BY id DESC LIMIT 1",
                           (ticket_id,)).fetchone()
        return dict(row) if row else None


def get_ticket_history(agent_id: int, ticket_id: int) -> list[dict[str, Any]]:
    """Full activity trail (newest first). Backend-checked."""
    with _read() as conn:
        _load_authorized_ticket(conn, agent_id, ticket_id)
        rows = conn.execute(
            "SELECT h.id, h.action, h.old_value, h.new_value, h.note, h.created_at, "
            "u.name AS actor_name, u.role AS actor_role FROM ticket_history h "
            "LEFT JOIN users u ON u.id = h.actor_id WHERE h.ticket_id = ? "
            "ORDER BY h.created_at DESC, h.id DESC", (ticket_id,)).fetchall()
        return [dict(r) for r in rows]


def get_ticket_details(agent_id: int, ticket_id: int) -> dict[str, Any]:
    """Everything the detail view needs. Raises PermissionDenied for tickets not assigned to the agent."""
    with _read() as conn:
        ticket = dict(_load_authorized_ticket(conn, agent_id, ticket_id))
        customer = conn.execute("SELECT id, name, email FROM users WHERE id = ?",
                                (ticket["customer_id"],)).fetchone()
    awaiting = str(ticket.get("assignment_status") or "").lower() == ASSIGNMENT_AWAITING.lower()
    return {
        "ticket": ticket,
        "customer": dict(customer) if customer else None,
        "ai_prediction": get_ai_prediction(ticket_id),
        "history": get_ticket_history(agent_id, ticket_id),
        "awaiting_response": awaiting,
        "can_work": not awaiting,
    }


def update_ticket_status(agent_id: int, ticket_id: int, new_status: str, note: Optional[str] = None) -> dict[str, Any]:
    """
    Pending / In Progress / Resolved. Resolving requires a resolution note (given now or saved earlier).
    Writes the ticket update and the history record in one transaction.
    """
    new_status = _canon_status(new_status)
    note = _clean_text(note, "Note")
    with _transaction() as conn:
        ticket = _load_authorized_ticket(conn, agent_id, ticket_id)
        _ensure_accepted(ticket)
        old_status = _status_or_raw(ticket["status"])
        if old_status == new_status:
            raise ValidationError(f"Ticket is already '{new_status}'.")
        if new_status == "Resolved" and not (note or (ticket["resolution_notes"] or "").strip()):
            raise ValidationError("A resolution note is required to mark a ticket as Resolved.")

        resolution = note if new_status == "Resolved" and note else None
        cur = conn.execute(
            "UPDATE tickets SET status = ?, resolution_notes = COALESCE(?, resolution_notes), updated_at = ? "
            "WHERE id = ? AND assigned_agent_id = ?",
            (new_status, resolution, _now(), ticket_id, agent_id))
        if cur.rowcount != 1:  # lost the ticket (e.g. reassigned) between check and update
            raise PermissionDenied("This ticket is no longer assigned to you.")
        log_ticket_event(conn, ticket_id, agent_id, "status_change", old_status, new_status, note)
        if resolution:
            log_ticket_event(conn, ticket_id, agent_id, "resolution_note", None, None, resolution)
    return {"ticket_id": ticket_id, "old_status": old_status, "new_status": new_status}


def add_resolution_note(agent_id: int, ticket_id: int, note: str, mark_resolved: bool = False) -> dict[str, Any]:
    """
    Saves the resolution note / response (latest text is kept on the ticket, every note is kept in history).
    mark_resolved=True also moves the ticket to Resolved.
    """
    note = _clean_text(note, "Resolution note", required=True)
    with _transaction() as conn:
        ticket = _load_authorized_ticket(conn, agent_id, ticket_id)
        _ensure_accepted(ticket)
        old_status = _status_or_raw(ticket["status"])
        new_status = "Resolved" if mark_resolved else old_status
        cur = conn.execute(
            "UPDATE tickets SET resolution_notes = ?, status = ?, updated_at = ? "
            "WHERE id = ? AND assigned_agent_id = ?",
            (note, new_status, _now(), ticket_id, agent_id))
        if cur.rowcount != 1:
            raise PermissionDenied("This ticket is no longer assigned to you.")
        log_ticket_event(conn, ticket_id, agent_id, "resolution_note", None, None, note)
        if new_status != old_status:
            log_ticket_event(conn, ticket_id, agent_id, "status_change", old_status, new_status, "Resolved with note")
    return {"ticket_id": ticket_id, "status": new_status}


def respond_to_assignment(agent_id: int, ticket_id: int, accept: bool, reason: Optional[str] = None) -> dict[str, Any]:
    """
    Accept or reject an assignment that is 'Awaiting Response'.
    Reject (reason required): ticket is returned to the unassigned pool (assigned_agent_id = NULL,
    assignment_status = 'Rejected') for the manager / Person 1's assignment logic to reassign.
    Requires the optional tickets.assignment_status column.
    """
    reason = _clean_text(reason, "Reason", required=not accept)
    with _transaction() as conn:
        if "assignment_status" not in _table_columns(conn, "tickets"):
            raise ValidationError("The accept/reject workflow is not enabled in this project's schema.")
        ticket = _load_authorized_ticket(conn, agent_id, ticket_id)
        if str(ticket["assignment_status"] or "").lower() != ASSIGNMENT_AWAITING.lower():
            raise ValidationError("This assignment has already been answered.")
        if accept:
            cur = conn.execute(
                "UPDATE tickets SET assignment_status = ?, updated_at = ? WHERE id = ? AND assigned_agent_id = ?",
                (ASSIGNMENT_ACCEPTED, _now(), ticket_id, agent_id))
            action = "assignment_accepted"
        else:
            cur = conn.execute(
                "UPDATE tickets SET assignment_status = ?, assigned_agent_id = NULL, status = 'Pending', "
                "updated_at = ? WHERE id = ? AND assigned_agent_id = ?",
                (ASSIGNMENT_REJECTED, _now(), ticket_id, agent_id))
            action = "assignment_rejected"
        if cur.rowcount != 1:
            raise PermissionDenied("This ticket is no longer assigned to you.")
        log_ticket_event(conn, ticket_id, agent_id, action, str(agent_id), None if accept else "unassigned", reason)
    return {"ticket_id": ticket_id, "accepted": bool(accept)}


# =============================================================================
# 5. DEMO DATA (TEMPORARY)  --  delete once Person 1/2/3 deliver the real data
#    Writes ONLY to DEMO_DB_PATH. Reads the CSV read-only. Everything except
#    subject/body/type/queue/priority is SYNTHETIC (customers, agents, status,
#    assignment, sentiment, AI predictions).
# =============================================================================
_DEMO_DDL = """
CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY, customer_id INTEGER, subject TEXT, description TEXT, category TEXT,
    priority TEXT, status TEXT DEFAULT 'Pending', assigned_agent_id INTEGER, resolution_notes TEXT,
    sentiment TEXT, ticket_type TEXT, assignment_status TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS ticket_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER NOT NULL, actor_id INTEGER, action TEXT NOT NULL,
    old_value TEXT, new_value TEXT, note TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS ai_predictions (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER NOT NULL, predicted_type TEXT,
    predicted_category TEXT, predicted_priority TEXT, predicted_sentiment TEXT, confidence REAL,
    model_name TEXT, created_at TEXT);
"""
_NEG = ("unacceptable", "frustrat", "disappoint", "urgent", "outage", "broken", "failed", "not working",
        "problem", "issue", "error", "unable", "critical", "immediately")
_POS = ("thank", "great", "appreciate", "happy", "pleased", "excellent")


def _mock_sentiment(text: str) -> str:
    t = text.lower()
    neg, pos = sum(w in t for w in _NEG), sum(w in t for w in _POS)
    return "Negative" if neg > pos and neg >= 2 else "Positive" if pos > neg else "Neutral"


def list_demo_agents() -> list[dict[str, Any]]:
    """Agents in the demo DB (used by the sidebar login simulator in demo mode)."""
    with _read() as conn:
        return [dict(r) for r in conn.execute("SELECT id, name, email, role FROM users WHERE role = 'agent' ORDER BY id")]


def demo_db_exists() -> bool:
    if not Path(DEMO_DB_PATH).exists():
        return False
    with _read() as conn:
        return bool(_table_columns(conn, "tickets"))


def bootstrap_demo_db(n_tickets: int = 300, seed: int = 42, force: bool = False) -> str:
    """Builds the separate demo DB from the cleaned CSV. Returns a status message."""
    if demo_db_exists() and not force:
        return "Demo database already exists."
    if not Path(DATASET_PATH).exists():
        raise FileNotFoundError(f"Dataset not found at {DATASET_PATH}. Set SUPPORTIQ_DATASET_PATH.")
    if force and Path(DEMO_DB_PATH).exists():
        Path(DEMO_DB_PATH).unlink()

    rng = random.Random(seed)
    with open(DATASET_PATH, newline="", encoding="utf-8-sig") as f:  # read-only
        rows = list(csv.DictReader(f))
    rows = rng.sample(rows, min(n_tickets, len(rows)))

    agents = [(1, "Sara Ahmed"), (2, "Omar Hassan"), (3, "Nour Khaled")]
    first = ["Ali", "Mona", "Youssef", "Laila", "Karim", "Hana", "Tarek", "Dina", "Mostafa", "Salma"]
    last = ["Mahmoud", "Ibrahim", "Farouk", "Said", "Nabil", "Adel", "Zaki", "Fathy"]
    customers = [(100 + i, f"{rng.choice(first)} {rng.choice(last)}") for i in range(1, 41)]
    all_cats = sorted({r["queue"] for r in rows})
    all_pris = ["High", "Medium", "Low"]
    all_types = sorted({r["type"] for r in rows})
    now = datetime.now(timezone.utc).replace(microsecond=0)
    fmt = "%Y-%m-%d %H:%M:%S"

    with _transaction() as conn:
        conn.executescript(_DEMO_DDL)
        for uid, name in agents:
            conn.execute("INSERT INTO users VALUES (?,?,?,?)", (uid, name, f"{name.split()[0].lower()}@supportiq.demo", "agent"))
        conn.execute("INSERT INTO users VALUES (?,?,?,?)", (4, "Demo Manager", "manager@supportiq.demo", "manager"))
        for cid, name in customers:
            conn.execute("INSERT INTO users VALUES (?,?,?,?)", (cid, name, f"{name.split()[0].lower()}{cid}@mail.demo", "customer"))

        for i, r in enumerate(rows, start=1):
            body = (r["body"] or "").strip()
            subject = (r["subject"] or "").strip() or (body[:60] + "...")
            created = now - timedelta(hours=rng.randint(2, 24 * 30))
            status = rng.choices(STATUSES, weights=[45, 30, 25])[0]
            agent = rng.choice(agents)[0] if rng.random() < 0.85 else None
            assign = None
            if agent:
                assign = ASSIGNMENT_AWAITING if (status == "Pending" and rng.random() < 0.3) else ASSIGNMENT_ACCEPTED
                if assign == ASSIGNMENT_AWAITING:
                    status = "Pending"
            notes = "Issue investigated and resolved; customer informed by email." if status == "Resolved" else None
            sentiment = _mock_sentiment(subject + " " + body)
            updated = created
            conn.execute(
                "INSERT INTO tickets (id, customer_id, subject, description, category, priority, status, "
                "assigned_agent_id, resolution_notes, sentiment, ticket_type, assignment_status, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (i, rng.choice(customers)[0], subject, body, r["queue"], (r["priority"] or "medium").title(), status,
                 agent, notes, sentiment, r["type"], assign, created.strftime(fmt), created.strftime(fmt)))
            log_ticket_event(conn, i, 4, "ticket_created", None, "Pending", "Imported from cleaned dataset (demo)")
            conn.execute("UPDATE ticket_history SET created_at = ? WHERE ticket_id = ?", (created.strftime(fmt), i))
            if agent:
                t1 = created + timedelta(minutes=rng.randint(5, 90))
                log_ticket_event(conn, i, 4, "assignment", None, str(agent), "Assigned to agent (demo)")
                conn.execute("UPDATE ticket_history SET created_at = ? WHERE id = last_insert_rowid()", (t1.strftime(fmt),))
                updated = t1
                if status in ("In Progress", "Resolved"):
                    t2 = t1 + timedelta(minutes=rng.randint(10, 300))
                    log_ticket_event(conn, i, agent, "status_change", "Pending", "In Progress", None)
                    conn.execute("UPDATE ticket_history SET created_at = ? WHERE id = last_insert_rowid()", (t2.strftime(fmt),))
                    updated = t2
                if status == "Resolved":
                    t3 = updated + timedelta(hours=rng.randint(1, 48))
                    log_ticket_event(conn, i, agent, "resolution_note", None, None, notes)
                    conn.execute("UPDATE ticket_history SET created_at = ? WHERE id = last_insert_rowid()", (t3.strftime(fmt),))
                    log_ticket_event(conn, i, agent, "status_change", "In Progress", "Resolved", None)
                    conn.execute("UPDATE ticket_history SET created_at = ? WHERE id = last_insert_rowid()", (t3.strftime(fmt),))
                    updated = t3
                conn.execute("UPDATE tickets SET updated_at = ? WHERE id = ?", (updated.strftime(fmt), i))

            ok = rng.random() < 0.85  # mock model is right ~85% of the time
            conn.execute(
                "INSERT INTO ai_predictions (ticket_id, predicted_type, predicted_category, predicted_priority, "
                "predicted_sentiment, confidence, model_name, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (i, r["type"] if ok else rng.choice(all_types), r["queue"] if ok else rng.choice(all_cats),
                 (r["priority"] or "medium").title() if ok else rng.choice(all_pris), sentiment,
                 round(rng.uniform(0.62, 0.98), 2), "MOCK-DEMO (replace with Person 3 model)", created.strftime(fmt)))
    return f"Demo database created with {len(rows)} tickets at {DEMO_DB_PATH}."
