from database.connection import get_connection


def get_all_departments():
    """Return all departments as a list of dicts."""
    conn = get_connection()
    rows = conn.execute("SELECT * FROM departments ORDER BY department_name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_department_by_name(department_name):
    """Return one department (dict) by its name, or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM departments WHERE department_name = ?", (department_name,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None
