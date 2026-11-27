from database.users import create_user


def register_customer(name, email, password):
    """Public sign-up. Always creates a 'customer' (nobody can self-register as agent/manager).
    Returns (success: bool, message: str)."""
    if not name.strip() or "@" not in email or len(password) < 6:
        return False, "Invalid data (name required, valid email, password at least 6 characters)."
    user_id = create_user(name, email, password, role="customer")
    if user_id is None:
        return False, "Email already registered."
    return True, "Account created. You can login now."
