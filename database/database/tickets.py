from database.connection import get_connection

# Ticket + its department name + its latest AI prediction.
# The prediction is found through ticket_history.prediction_id (ERD: "Generates").
# LEFT JOIN keeps tickets that have no prediction or department yet.
_TICKET_SELECT = """
    SELECT t.*, d.department_name,
           p.ticket_type, p.predicted_priority, p.sentiment, p.model_version, p.confidence
    FROM tickets t
    LEFT JOIN departments d ON d.department_id = t.department_id
    LEFT JOIN predictions p ON p.prediction_id = (
        SELECT h.prediction_id FROM ticket_history h
        WHERE h.ticket_id = t.ticket_id AND h.prediction_id IS NOT NULL
        ORDER BY h.history_id DESC LIMIT 1
    )
"""


def create_ticket(ticket_data: dict) -> int:
    """Create a ticket and return its ticket_id.
    Required keys: user_id, subject, description.
    Optional keys: channel, department_id."""
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO tickets (user_id, department_id, subject, description, channel)
           VALUES (?, ?, ?, ?, ?)""",
        (
            ticket_data["user_id"],
            ticket_data.get("department_id"),
            ticket_data["subject"],
            ticket_data["description"],
            ticket_data.get("channel"),
        ),
    )
    conn.commit()
    ticket_id = cur.lastrowid
    conn.close()
    return ticket_id


def get_ticket(ticket_id):
    """Return one ticket (with department and AI prediction) or None."""
    conn = get_connection()
    row = conn.execute(_TICKET_SELECT + " WHERE t.ticket_id = ?", (ticket_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_tickets_by_customer(user_id):
    """Return all tickets created by one customer, newest first."""
    conn = get_connection()
    rows = conn.execute(
        _TICKET_SELECT + " WHERE t.user_id = ? ORDER BY t.created_at DESC, t.ticket_id DESC",
        (user_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_tickets():
    """Return every ticket (for agents and managers), newest first."""
    conn = get_connection()
    rows = conn.execute(
        _TICKET_SELECT + " ORDER BY t.created_at DESC, t.ticket_id DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_ticket_department(ticket_id, department_id):
    """Route a ticket to a department."""
    conn = get_connection()
    conn.execute(
        "UPDATE tickets SET department_id = ?, updated_at = CURRENT_TIMESTAMP WHERE ticket_id = ?",
        (department_id, ticket_id),
    )
    conn.commit()
    conn.close()


def update_ticket_status(ticket_id, new_status, user_id, note=None):
    """Change a ticket's status and log the change in ticket_history.
    user_id = the user making the change. Put the resolution text in `note`."""
    conn = get_connection()
    old = conn.execute("SELECT status FROM tickets WHERE ticket_id = ?", (ticket_id,)).fetchone()
    conn.execute(
        "UPDATE tickets SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE ticket_id = ?",
        (new_status, ticket_id),
    )
    conn.execute(
        """INSERT INTO ticket_history (ticket_id, user_id, old_status, new_status, note)
           VALUES (?, ?, ?, ?, ?)""",
        (ticket_id, user_id, old["status"] if old else None, new_status, note),
    )
    conn.commit()
    conn.close()
