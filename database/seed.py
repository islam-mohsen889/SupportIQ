from database.init_db import init_db
from database.users import create_user, get_user_by_email

# Demo accounts used for testing (password: 123456).
ACCOUNTS = [
    ("Test Customer", "customer@test.com", "123456", "customer"),
    ("Test Agent", "agent@test.com", "123456", "agent"),
    ("Test Manager", "manager@test.com", "123456", "manager"),
]


def seed():
    """Create the tables and the demo accounts (skips accounts that already exist)."""
    init_db()
    for name, email, pwd, role in ACCOUNTS:
        if not get_user_by_email(email):
            create_user(name, email, pwd, role)


if __name__ == "__main__":
    seed()
    print("Seed done. Demo accounts (password 123456):")
    for _, email, _, role in ACCOUNTS:
        print(f"  {role:9} -> {email}")
