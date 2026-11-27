from database.seed import seed
from database.users import get_user_by_email
from database.departments import get_all_departments, get_department_by_name
from database.tickets import (create_ticket, get_ticket, get_tickets_by_customer,
                              get_all_tickets, set_ticket_department, update_ticket_status)
from database.predictions import save_prediction, get_prediction
from database.history import get_ticket_history
from auth.login import login_user
from auth.register import register_customer

seed()

# 1) Login: correct password accepted, wrong password rejected
assert login_user("customer@test.com", "123456"), "login failed"
assert login_user("customer@test.com", "wrong") is None, "wrong password accepted"
print("OK  login")

# 2) Register (second run says 'Email already registered', which is expected)
ok, msg = register_customer("Test Person", "person_test@test.com", "abcdef")
print("OK  register ->", msg)

# 3) Departments seeded
departments = get_all_departments()
assert len(departments) >= 1
print("OK  departments:", [d["department_name"] for d in departments])

# 4) Ticket -> department -> prediction -> status change -> history
customer = get_user_by_email("customer@test.com")
agent = get_user_by_email("agent@test.com")
tid = create_ticket({"user_id": customer["user_id"], "subject": "Wi-Fi",
                     "description": "Not connecting", "channel": "Email"})
set_ticket_department(tid, get_department_by_name("Technical Support")["department_id"])
save_prediction(tid, "Technical issue", "High", "Negative", model_version="v1", confidence=0.91)
update_ticket_status(tid, "Resolved", agent["user_id"], note="Reset the router")

ticket = get_ticket(tid)
assert ticket["status"] == "Resolved"
assert ticket["department_name"] == "Technical Support"
assert ticket["predicted_priority"] == "High" and ticket["confidence"] == 0.91
print("OK  ticket:", ticket)

history = get_ticket_history(tid)
assert history[0]["prediction_id"] is not None and history[0]["note"] == "AI analysis"  # prediction -> history link
assert history[-1]["old_status"] == "Open" and history[-1]["changed_by_name"] == "Test Agent"
print("OK  history:", history)

assert get_prediction(tid)["model_version"] == "v1"
assert any(t["ticket_id"] == tid for t in get_tickets_by_customer(customer["user_id"]))
print("OK  total tickets:", len(get_all_tickets()))
print("\nALL TESTS PASSED")
