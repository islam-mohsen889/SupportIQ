from database.users import get_user_by_email, verify_password


def login_user(email, password):
    """Return the user dict (user_id, name, email, role) if the credentials are valid, else None."""
    user = get_user_by_email(email)
    if user and verify_password(password, user["password_hash"]):
        user.pop("password_hash")  # never pass the hash on to the UI
        return user
    return None  # same result for unknown email and wrong password
