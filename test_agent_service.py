import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.update(SUPPORTIQ_AGENT_DEMO="1", SUPPORTIQ_DEMO_DB_PATH="/tmp/demo_test.db",
                  SUPPORTIQ_DATASET_PATH=os.environ.get("SUPPORTIQ_DATASET_PATH", "data/cleaned_dataset.csv"))
if os.path.exists("/tmp/demo_test.db"): os.remove("/tmp/demo_test.db")
import hashlib; h0 = hashlib.md5(open(os.environ["SUPPORTIQ_DATASET_PATH"],"rb").read()).hexdigest()
from services import agent_service as s
print(s.bootstrap_demo_db()); print("schema problems:", s.verify_schema())
a1, a2 = 1, 2
st = s.get_agent_dashboard_stats(a1); print({k: st[k] for k in ("total","pending","in_progress","resolved","awaiting_response","resolution_rate","avg_resolution_hours")})
assert st["total"] == st["pending"]+st["in_progress"]+st["resolved"]
ts = s.list_agent_tickets(a1); print(len(ts), ts[0]["priority"])
assert all(s.get_ticket_details(a1, t["id"]) for t in ts[:5])
# filters/search
print("filter", len(s.list_agent_tickets(a1, statuses=["pending"], priorities=["high"])))
cat = s.get_filter_options(a1)["categories"][0]; print("cat", cat, len(s.list_agent_tickets(a1, categories=[cat])))
print("kw", len(s.list_agent_tickets(a1, search="invoice")), "id", [t["id"] for t in s.list_agent_tickets(a1, search="#%d" % ts[3]["id"])][:3])
print("wild", len(s.list_agent_tickets(a1, search="100%_")))
# permissions
other = s.list_agent_tickets(a2)[0]["id"]
for fn in (lambda: s.get_ticket_details(a1, other), lambda: s.update_ticket_status(a1, other, "Resolved", "x"),
           lambda: s.add_resolution_note(a1, other, "hack"), lambda: s.respond_to_assignment(a1, other, True),
           lambda: s.get_ticket_history(a1, other), lambda: s.update_ticket_status(101, ts[0]["id"], "Pending")):
    try: fn(); print("FAIL no error")
    except s.PermissionDenied as e: print("denied:", e)
# workflow
aw = [t for t in s.list_agent_tickets(a1) if t["assignment_status"]=="Awaiting Response"][0]["id"]
try: s.update_ticket_status(a1, aw, "In Progress")
except s.ValidationError as e: print("blocked:", e)
s.respond_to_assignment(a1, aw, True); s.update_ticket_status(a1, aw, "In Progress", "starting")
try: s.update_ticket_status(a1, aw, "Resolved")
except s.ValidationError as e: print("blocked:", e)
s.add_resolution_note(a1, aw, "Fixed by resetting config", mark_resolved=True)
print([ (h["action"],h["old_value"],h["new_value"]) for h in s.get_ticket_history(a1, aw)][:5])
rj = [t for t in s.list_agent_tickets(a1) if t["assignment_status"]=="Awaiting Response"][0]["id"]
try: s.respond_to_assignment(a1, rj, False)
except s.ValidationError as e: print("blocked:", e)
s.respond_to_assignment(a1, rj, False, "On leave")
try: s.get_ticket_details(a1, rj)
except s.PermissionDenied: print("rejected ticket no longer accessible")
try: s.update_ticket_status(a1, ts[0]["id"], "Closed")
except s.ValidationError as e: print("blocked:", e)
print(s.get_ticket_details(a1, ts[0]["id"])["ai_prediction"])
assert h0 == hashlib.md5(open(os.environ["SUPPORTIQ_DATASET_PATH"],"rb").read()).hexdigest(); print("dataset untouched OK")
