from database.connection import get_connection


def get_ticket_history(ticket_id):
    """Return all status changes of a ticket in time order,
    including the name of the user who made each change."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT h.*, u.name AS changed_by_name
           FROM ticket_history h
           JOIN users u ON u.user_id = h.user_id
           WHERE h.ticket_id = ?
           ORDER BY h.changed_at, h.history_id""",
        (ticket_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
