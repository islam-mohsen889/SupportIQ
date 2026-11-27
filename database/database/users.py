import hashlib
import hmac
import os
import sqlite3
from database.connection import get_connection


def hash_password(password: str) -> str:
    """Hash a password with a random salt. Returns 'salt$hash'."""
    salt = os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return f"{salt}${h}"


def verify_password(password: str, stored: str) -> bool:
    """Check a plain password against a stored 'salt$hash' value."""
    salt, h = stored.split("$")
    new_h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    return hmac.compare_digest(new_h, h)


def create_user(name, email, password, role="customer"):
    """Insert a new user. Returns the new user_id, or None if the email already exists."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
            (name.strip(), email.lower().strip(), hash_password(password), role),
        )
        conn.commit()
        return cur.lastrowid
    except sqlite3.IntegrityError:  # duplicate email
        return None
    finally:
        conn.close()


def get_user_by_email(email):
    """Return the user (as a dict, including password_hash) or None."""
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(user_id):
    """Return the user (as a dict, without password_hash) or None."""
    conn = get_connection()
    row = conn.execute(
        "SELECT user_id, name, email, role FROM users WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


def get_users_by_role(role):
    """Return all users with the given role (without password_hash)."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT user_id, name, email, role FROM users WHERE role = ?", (role,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
