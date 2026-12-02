import streamlit as st
from services.customer_service import submit_customer_ticket, DuplicateTicketError
from app import data
from database.history import get_ticket_history
from database.tickets import get_ticket
from app.ui import (esc, toast, flash, stat, ticket_card, chips, timeline, chart_card, count_by, status_filter, more_button,
                    stretch, STATUS_COLORS, PRIORITY_COLORS)

def render_customer(user):
    uid = user["user_id"]
    tickets = data.customer_tickets(uid)
    sc = count_by(tickets, "status", "Unknown")
    stats = {"total": len(tickets), "open": sc.get("Open", 0), "pending": sc.get("Pending", 0), "in_progress": sc.get("In Progress", 0),
             "resolved": sc.get("Resolved", 0), "closed": sc.get("Closed", 0)}
    cols = st.columns(6)
    for c, (label, key, color) in zip(cols, [("All requests", "total", "#B45309"), ("Open", "open", "#B45309"), ("Pending", "pending", "#D97706"), ("In progress", "in_progress", "#CA8A04"), ("Resolved", "resolved", "#4F8A63"), ("Closed", "closed", "#78716C")]):
        c.markdown(stat(label, stats[key], color), unsafe_allow_html=True)
    st.write("")
    t_new, t_hist, t_act = st.tabs(["＋  New request", "◷  Request history", "✧  My activity"])

    with t_new:
        left, right = st.columns([1.35, .85], gap="large")
        with left, st.container(key="newreq"):
            st.markdown('<p class="panel-t">Tell us what happened</p><p class="panel-s">A clear title helps the support team understand your issue quickly.</p>', unsafe_allow_html=True)
            with st.form("new_ticket", clear_on_submit=True):
                subject = st.text_input("Subject", placeholder="Example: I was charged twice for my order")
                description = st.text_area("Describe the issue", height=150, placeholder="What happened, when it started, and what you already tried…")
                channel = st.selectbox("Preferred contact channel", ["Web", "Email", "Phone", "Live Chat"])
                sent = st.form_submit_button("Submit request", **stretch(st.form_submit_button))
            if sent:
                try:
                    tid = submit_customer_ticket(uid, subject, description, channel)
                    data.refresh()
                    flash("success", "Request submitted", f"Ticket {tid} is saved and waiting for an agent.")
                    st.rerun()
                except DuplicateTicketError as exc:
                    toast("info", "Already submitted", str(exc))
                except ValueError as exc:
                    toast("error", "Check your request", str(exc))
        with right:
            st.markdown("""<div class="fcard"><p class="panel-t">Writing a good subject</p><p class="panel-s">One short line that names the problem.</p>
<div class="tip y"><b>✓</b><span>Unable to reset my password</span></div><div class="tip y"><b>✓</b><span>Payment deducted but order not confirmed</span></div>
<div class="tip n"><b>✕</b><span>Urgent</span></div><div class="tip n"><b>✕</b><span>I need help</span></div></div>""", unsafe_allow_html=True)
            st.write("")
            st.markdown("""<div class="fcard"><p class="panel-t">What happens next</p><ul class="steps"><li>Your request is saved securely.</li>
<li>AI reads it and suggests a type and priority.</li><li>An agent picks it up and you follow every update in Request history.</li></ul></div>""", unsafe_allow_html=True)

    with t_hist:
        _history(tickets)
    with t_act:
        _activity(tickets)


@st.fragment
def _history(tickets):
    if not tickets:
        st.info("You have not submitted any requests yet. Start with the New request tab.")
    else:
        by_id = {t["ticket_id"]: t for t in tickets}
        with st.container(key="finder"):
            pick = st.selectbox("Find a request", list(by_id), index=None, key="cust_find",
                                placeholder="Type a ticket number or a word from the subject…",
                                format_func=lambda i: f"{i}  ·  {by_id[i]['subject']}")
            chosen = status_filter([s for s in STATUS_COLORS if any(t["status"] == s for t in tickets)], "cust_status")
        if pick:
            t = get_ticket(pick)
            with st.container(key="detail"):
                st.markdown(f"### Ticket {pick} · {esc(t['subject'])}")
                st.write(t["description"])
                st.markdown(f'<div class="m" style="display:flex;gap:.4rem;flex-wrap:wrap;margin:.6rem 0 1rem">{chips(t, show_sentiment=False)}</div>', unsafe_allow_html=True)
                h = get_ticket_history(pick)
                if h:
                    st.markdown('<p class="panel-t">Activity timeline</p>', unsafe_allow_html=True)
                    st.markdown(timeline(h), unsafe_allow_html=True)
        else:
            rows = [t for t in tickets if not chosen or t["status"] in chosen]
            if not rows: st.info("No requests match this filter.")
            n = more_button("cust_n", len(rows))
            st.markdown("".join(ticket_card(t, show_sentiment=False) for t in rows[:n]), unsafe_allow_html=True)



@st.fragment
def _activity(tickets):
    if not tickets:
        st.info("Your activity will appear after you submit your first request.")
    else:
        a, b = st.columns(2, gap="large")
        with a: chart_card("c_status", "Request status", "Where your requests stand", "donut", count_by(tickets, "status", "Unknown", list(STATUS_COLORS)), STATUS_COLORS)
        with b: chart_card("c_prio", "Priority assigned", "AI-suggested urgency", "bars", count_by(tickets, "predicted_priority", "Awaiting analysis", ["High", "Medium", "Low"]), PRIORITY_COLORS)
