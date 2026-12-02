"""Ticket queries and updates using only columns defined in database/schema.sql."""
from database.connection import get_connection

_TICKET_SELECT = """
SELECT t.*, u.name, d.department_name,
       p.ticket_type, p.predicted_priority, p.sentiment, p.model_version, p.confidence
FROM tickets t
LEFT JOIN users u ON u.user_id=t.user_id
LEFT JOIN departments d ON d.department_id=t.department_id
LEFT JOIN predictions p ON p.prediction_id=(
    SELECT h.prediction_id FROM ticket_history h
    WHERE h.ticket_id=t.ticket_id AND h.prediction_id IS NOT NULL
    ORDER BY h.history_id DESC LIMIT 1)
"""

DEFAULT_STATUS = "Pending"   # a new ticket is waiting for an agent

def create_ticket(ticket_data):
    conn=get_connection()
    try:
        cur=conn.execute("INSERT INTO tickets (user_id,department_id,subject,description,channel,status) VALUES (?,?,?,?,?,?)",
            (ticket_data["user_id"],ticket_data.get("department_id"),ticket_data["subject"],ticket_data["description"],ticket_data.get("channel"),DEFAULT_STATUS))
        conn.commit(); return cur.lastrowid
    finally: conn.close()

def get_ticket(ticket_id):
    conn=get_connection()
    try:
        row=conn.execute(_TICKET_SELECT+" WHERE t.ticket_id=?",(ticket_id,)).fetchone()
        return dict(row) if row else None
    finally: conn.close()

def get_tickets_by_customer(user_id):
    conn=get_connection()
    try:
        rows=conn.execute(_TICKET_SELECT+" WHERE t.user_id=? ORDER BY t.created_at DESC,t.ticket_id DESC",(user_id,)).fetchall()
        return [dict(r) for r in rows]
    finally: conn.close()

def get_all_tickets():
    conn=get_connection()
    try:
        return [dict(r) for r in conn.execute(_TICKET_SELECT+" ORDER BY t.created_at DESC,t.ticket_id DESC").fetchall()]
    finally: conn.close()

def set_ticket_department(ticket_id, department_id):
    conn=get_connection()
    try:
        conn.execute("UPDATE tickets SET department_id=?,updated_at=CURRENT_TIMESTAMP WHERE ticket_id=?",(department_id,ticket_id))
        conn.commit()
    finally: conn.close()

def update_ticket_status(ticket_id,new_status,user_id,note=None):
    conn=get_connection()
    try:
        old=conn.execute("SELECT status FROM tickets WHERE ticket_id=?",(ticket_id,)).fetchone()
        if old is None: raise ValueError("Ticket not found.")
        conn.execute("UPDATE tickets SET status=?,updated_at=CURRENT_TIMESTAMP WHERE ticket_id=?",(new_status,ticket_id))
        conn.execute("INSERT INTO ticket_history (ticket_id,user_id,old_status,new_status,note) VALUES (?,?,?,?,?)",
                     (ticket_id,user_id,old["status"],new_status,note))
        conn.commit()
    finally: conn.close()
