from database.connection import get_connection
from database.init_db import init_db
from database.departments import get_department_by_name
from database.predictions import save_prediction
from database.tickets import create_ticket, set_ticket_department, update_ticket_status
from database.users import create_user, get_user_by_email

# Demo accounts used for testing (password: 123456).
ACCOUNTS = [
    ("Test Customer", "customer@test.com", "123456", "customer"),
    ("Test Agent", "agent@test.com", "123456", "agent"),
    ("Test Manager", "manager@test.com", "123456", "manager"),
    # Extra customers so the demo data looks like a real support desk.
    ("Sara Ahmed", "sara@test.com", "123456", "customer"),
    ("Omar Khaled", "omar@test.com", "123456", "customer"),
]

# Demo tickets, created only when the tickets table is empty (so real data is never touched).
# (customer email, subject, description, channel, department, status,
#  ticket_type, priority, sentiment, days_ago)
DEMO_TICKETS = [
    ("customer@test.com", "Unable to sign in after password reset",
     "I keep getting an error every time I try to sign in, even after resetting my password twice.",
     "Web", "Technical Support", "Open", "Incident", "High", "Negative", 9),
    ("customer@test.com", "Question about my last invoice",
     "I was charged twice for the same month and would like someone to check my last invoice.",
     "Email", "Billing Department", "Resolved", "Problem", "Medium", "Negative", 8),
    ("customer@test.com", "Request to upgrade my plan",
     "I would like to upgrade to the premium plan, please tell me how to do it and what it costs.",
     "Live Chat", "Product Support", "Pending", "Request", "Low", "Neutral", 1),
    ("sara@test.com", "Refund for a cancelled order",
     "I cancelled my order last week and still have not received my refund. Please update me.",
     "Phone", "Refund Department", "In Progress", "Request", "High", "Negative", 7),
    ("sara@test.com", "App crashes when uploading files",
     "The mobile app closes by itself every time I try to upload a file larger than 5 MB.",
     "Web", "Technical Support", "Open", "Incident", "High", "Negative", 6),
    ("sara@test.com", "Thank you for the quick help",
     "I just wanted to say the support team solved my issue very fast, great service, thank you.",
     "Email", "Customer Retention", "Closed", "Request", "Low", "Positive", 10),
    ("sara@test.com", "Change my registered email address",
     "Please change the email address on my account to my new work email, the old one is no longer used.",
     "Web", "Product Support", "Pending", "Change", "Low", "Neutral", 0),
    ("omar@test.com", "Want to cancel my subscription",
     "The service is too expensive for me now and I am thinking about cancelling my subscription.",
     "Phone", "Customer Retention", "In Progress", "Request", "Medium", "Negative", 5),
    ("omar@test.com", "Dashboard shows wrong numbers",
     "The monthly report on my dashboard shows numbers that do not match my real orders at all.",
     "Live Chat", "Technical Support", "Resolved", "Problem", "Medium", "Neutral", 4),
    ("omar@test.com", "Payment failed but money was deducted",
     "My card payment failed on the website but the amount was still taken from my account today.",
     "Web", "Billing Department", "Open", "Incident", "High", "Negative", 2),
    ("omar@test.com", "How do I export my data?",
     "Could you explain how I can export all my account data to a file for my own records?",
     "Email", "Product Support", "Closed", "Request", "Low", "Neutral", 11),
    ("customer@test.com", "Update shipping address policy",
     "I would like to know if the shipping address of an existing order can still be changed.",
     "Live Chat", "Product Support", "Pending", "Change", "Medium", "Neutral", 0),
]

MODEL_VERSION = "demo-seed"


def seed_demo_tickets():
    """Insert demo tickets with AI results and history, only if there are no tickets yet."""
    conn = get_connection()
    try:
        if conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] > 0:
            return
    finally:
        conn.close()

    agent = get_user_by_email("agent@test.com")
    for email, subject, desc, channel, dept, status, ttype, prio, sent, days_ago in DEMO_TICKETS:
        customer = get_user_by_email(email)
        department = get_department_by_name(dept)
        if not customer or not agent or not department:
            continue
        ticket_id = create_ticket({"user_id": customer["user_id"], "subject": subject,
                                   "description": desc, "channel": channel})
        save_prediction(ticket_id, ttype, prio, sent, MODEL_VERSION, 0.9, customer["user_id"])
        set_ticket_department(ticket_id, department["department_id"])
        if status != "Pending":
            update_ticket_status(ticket_id, status, agent["user_id"], note="Demo data")
        # Spread the tickets over the last days so the charts look realistic.
        conn = get_connection()
        try:
            conn.execute("UPDATE tickets SET created_at = datetime('now', ?) WHERE ticket_id = ?",
                         (f"-{days_ago} days", ticket_id))
            conn.commit()
        finally:
            conn.close()


def seed():
    """Create the tables, the demo accounts and demo tickets (skips whatever already exists)."""
    init_db()
    for name, email, pwd, role in ACCOUNTS:
        if not get_user_by_email(email):
            create_user(name, email, pwd, role)
    seed_demo_tickets()


if __name__ == "__main__":
    seed()
    print("Seed done. Demo accounts (password 123456):")
    for _, email, _, role in ACCOUNTS:
        print(f"  {role:9} -> {email}")
