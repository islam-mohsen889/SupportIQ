from database.connection import get_connection


def save_prediction(ticket_id, ticket_type, predicted_priority, sentiment,
                    model_version=None, confidence=None, user_id=None, note="AI analysis"):
    """Save an AI result for a ticket and return its prediction_id.

    In the ERD a prediction is linked to a ticket through TICKET_HISTORY ("Generates"),
    so this function also writes a ticket_history row that points to the new prediction.
    user_id = the user that triggered the analysis (defaults to the ticket's creator)."""
    conn = get_connection()
    try:
        ticket = conn.execute(
            "SELECT user_id, status FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
        if ticket is None:
            raise ValueError(f"Ticket {ticket_id} does not exist")

        cur = conn.execute(
            """INSERT INTO predictions
                   (ticket_type, predicted_priority, sentiment, model_version, confidence)
               VALUES (?, ?, ?, ?, ?)""",
            (ticket_type, predicted_priority, sentiment, model_version, confidence),
        )
        prediction_id = cur.lastrowid

        conn.execute(
            """INSERT INTO ticket_history
                   (ticket_id, user_id, prediction_id, old_status, new_status, note)
               VALUES (?, ?, ?, NULL, ?, ?)""",
            (ticket_id, user_id or ticket["user_id"], prediction_id, ticket["status"], note),
        )
        conn.commit()
        return prediction_id
    finally:
        conn.close()


def get_prediction(ticket_id):
    """Return the latest AI result of a ticket (dict) or None."""
    conn = get_connection()
    row = conn.execute(
        """SELECT p.* FROM predictions p
           JOIN ticket_history h ON h.prediction_id = p.prediction_id
           WHERE h.ticket_id = ?
           ORDER BY h.history_id DESC LIMIT 1""",
        (ticket_id,),
    ).fetchone()
    conn.close()
    return dict(row) if row else None
