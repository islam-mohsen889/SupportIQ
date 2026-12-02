"""Customer operations backed exclusively by the SupportIQ SQLite schema."""
from database.tickets import create_ticket, get_ticket, get_tickets_by_customer
from database.history import get_ticket_history

class DuplicateTicketError(Exception):
    def __init__(self, ticket_id):
        self.ticket_id = ticket_id
        super().__init__(f"A similar open ticket already exists: ticket {ticket_id}")

def get_customer_tickets(user_id):
    return get_tickets_by_customer(user_id) if user_id else []

def submit_customer_ticket(user_id, subject, description, channel):
    if not user_id:
        raise ValueError("Customer is not logged in.")
    subject = (subject or "").strip()
    description = (description or "").strip()
    if len(subject) < 5:
        raise ValueError("Subject must contain at least 5 characters.")
    if len(description) < 20:
        raise ValueError("Please describe the issue in at least 20 characters.")
    # Duplicate detection uses existing ticket fields only; no schema additions.
    existing = get_tickets_by_customer(user_id)
    for item in existing:
        if (item.get("status", "").lower() not in ("resolved", "closed")
                and item.get("subject", "").strip().casefold() == subject.casefold()):
            raise DuplicateTicketError(item["ticket_id"])
    ticket_id = create_ticket({"user_id": user_id, "subject": subject,
                               "description": description, "channel": channel})
    _attach_ai(ticket_id, subject, description, user_id)
    return ticket_id


def _attach_ai(ticket_id, subject, description, user_id):
    """Run the trained models on the new ticket and store the result. Never blocks the ticket."""
    try:
        from src.ai_service import analyze_ticket
        from database.predictions import save_prediction
        res = analyze_ticket(subject, description)
        if res:
            save_prediction(ticket_id, res["ticket_type"], res["predicted_priority"], res["sentiment"],
                            res["model_version"], res["confidence"], user_id)
    except Exception:
        pass

def get_customer_ticket_details(ticket_id, user_id):
    ticket = get_ticket(ticket_id)
    if not ticket or ticket.get("user_id") != user_id:
        return None, []
    return ticket, get_ticket_history(ticket_id)

def get_customer_statistics(user_id):
    tickets = get_customer_tickets(user_id)
    statuses = [str(t.get("status") or "").lower() for t in tickets]
    return {"total": len(tickets), "open": sum(s == "open" for s in statuses),
            "closed": sum(s == "closed" for s in statuses),
            "resolved": sum(s == "resolved" for s in statuses),
            "pending": sum(s == "pending" for s in statuses),
            "in_progress": sum(s == "in progress" for s in statuses)}
