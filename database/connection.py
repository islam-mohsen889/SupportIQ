import os
import sqlite3
from pathlib import Path

# The database is a single file in the project root folder.
DB_PATH = Path(os.environ.get("SUPPORTIQ_DB") or Path(__file__).resolve().parent.parent / "supportiq.db")


def get_connection():
    """Open a connection to the SQLite database. Callers must close it."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # access columns by name: row["email"]
    conn.execute("PRAGMA foreign_keys = ON")  # enforce foreign keys (off by default in SQLite)
    return conn
