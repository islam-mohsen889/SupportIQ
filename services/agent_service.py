"""Agent operations mapped to the existing SQLite ERD. No assignment columns are assumed."""
from database.connection import get_connection
from database.tickets import get_all_tickets, get_ticket, update_ticket_status
from database.history import get_ticket_history
from database.users import get_user_by_id

class AgentServiceError(Exception): pass

def _agent(agent_id):
    user=get_user_by_id(agent_id)
    if not user or user["role"]!="agent": raise AgentServiceError("Agent access is required.")
    return user

def list_agent_tickets(agent_id, search="", statuses=None, priorities=None, categories=None):
    _agent(agent_id)
    rows=get_all_tickets()
    q=(search or "").strip().lower()
    result=[]
    for t in rows:
        # The approved ERD has no assigned_agent_id. Agent workspace is therefore a shared queue.
        if q and q not in f"{t['ticket_id']} {t['subject']} {t['description']} {t.get('name','')}".lower(): continue
        if statuses and t.get("status") not in statuses: continue
        if priorities and t.get("predicted_priority") not in priorities: continue
        if categories and t.get("ticket_type") not in categories: continue
        result.append(t)
    return result

def get_ticket_details(agent_id,ticket_id):
    _agent(agent_id)
    t=get_ticket(ticket_id)
    if not t: raise AgentServiceError("Ticket not found.")
    conn=get_connection()
    try:
        customer=conn.execute("SELECT user_id,name,email FROM users WHERE user_id=?",(t["user_id"],)).fetchone()
        history=get_ticket_history(ticket_id)
        return {"ticket":t,"customer":dict(customer) if customer else None,"history":history}
    finally: conn.close()

def get_agent_dashboard_stats(agent_id):
    rows=list_agent_tickets(agent_id)
    def count(field):
        out={}
        for r in rows:
            k=str(r.get(field) or "Unknown")
            out[k]=out.get(k,0)+1
        return out
    statuses=[str(r.get("status") or "Pending").lower() for r in rows]
    total=len(rows); resolved=sum(s=="resolved" for s in statuses)
    return {"total":total,"open":sum(s=="open" for s in statuses),"pending":sum(s=="pending" for s in statuses),
            "in_progress":sum(s=="in progress" for s in statuses),"resolved":resolved,"closed":sum(s=="closed" for s in statuses),
            "resolution_rate":round(resolved*100/total,1) if total else 0,
            "by_status":count("status"),"by_priority":count("predicted_priority"),
            "by_category":count("ticket_type"),"by_sentiment":count("sentiment")}

def update_status(agent_id,ticket_id,status,note=""):
    _agent(agent_id)
    if status not in ("Open","In Progress","Pending","Resolved","Closed"):
        raise AgentServiceError("Invalid ticket status.")
    update_ticket_status(ticket_id,status,agent_id,note or None)

def run_ai(agent_id,ticket_id):
    """Analyze a ticket that has no AI result yet (e.g. created before the models were connected)."""
    _agent(agent_id)
    from src.ai_service import analyze_ticket
    from database.predictions import save_prediction
    t=get_ticket(ticket_id)
    if not t: raise AgentServiceError("Ticket not found.")
    res=analyze_ticket(t["subject"],t["description"])
    if not res: raise AgentServiceError("The AI models could not be loaded.")
    save_prediction(ticket_id,res["ticket_type"],res["predicted_priority"],res["sentiment"],res["model_version"],res["confidence"],agent_id)

def review_ai(agent_id,ticket_id,ticket_type,priority,sentiment):
    """Human-in-the-loop: the agent confirms or corrects what the AI predicted."""
    _agent(agent_id)
    from database.predictions import save_prediction
    save_prediction(ticket_id,ticket_type,priority,sentiment,"agent-review",None,agent_id,note="Reviewed by agent")

def get_filter_options(agent_id):
    rows=list_agent_tickets(agent_id)
    return {"statuses":sorted({r.get("status") for r in rows if r.get("status")}),
            "priorities":sorted({r.get("predicted_priority") for r in rows if r.get("predicted_priority")}),
            "categories":sorted({r.get("ticket_type") for r in rows if r.get("ticket_type")})}
