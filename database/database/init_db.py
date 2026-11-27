from pathlib import Path
from database.connection import get_connection

# Default departments. Edit this list to match your team's routing rules.
DEFAULT_DEPARTMENTS = [
    "Technical Support",
    "Billing Department",
    "Refund Department",
    "Customer Retention",
    "Product Support",
]


def init_db():
    """Create the tables (if missing) and insert the default departments.
    Safe to run many times."""
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    conn = get_connection()
    conn.executescript(schema)
    for name in DEFAULT_DEPARTMENTS:
        conn.execute("INSERT OR IGNORE INTO departments (department_name) VALUES (?)", (name,))
    conn.commit()
    conn.close()


if __name__ == "__main__":
    init_db()
    print("Database created.")
