import streamlit as st
from database.tickets import set_ticket_department
from app import data
from database.departments import get_all_departments
from app.ui import (esc, flash, stat, ticket_card, chart_card, count_by, more_button, stretch,
                    STATUS_COLORS, PRIORITY_COLORS, SENTIMENT_COLORS)

def render_manager(user):
    tickets = data.all_tickets(); total = len(tickets)
    status = count_by(tickets, "status", "Unknown")
    resolved = status.get("Resolved", 0)
    cols = st.columns(6)
    for c, (label, val, color) in zip(cols, [("Total tickets", total, "#B45309"), ("Open", status.get("Open", 0), "#B45309"), ("Pending", status.get("Pending", 0), "#D97706"),
                                            ("In progress", status.get("In Progress", 0), "#CA8A04"), ("Resolved", resolved, "#4F8A63"), ("Closed", status.get("Closed", 0), "#78716C")]):
        c.markdown(stat(label, val, color), unsafe_allow_html=True)
    st.caption(f"Resolution rate: {resolved / total:.0%}" if total else "Resolution rate: 0%")
    st.write("")
    if not total:
        st.info("No tickets yet. Charts fill in automatically as customers submit requests."); return
    a, b, c = st.columns(3, gap="large")
    with a: chart_card("m_status", "Ticket status", "Across all customers", "donut", count_by(tickets, "status", "Unknown", list(STATUS_COLORS)), STATUS_COLORS)
    with b: chart_card("m_prio", "Priority signals", "AI-suggested urgency", "bars", count_by(tickets, "predicted_priority", "Not analyzed", ["High", "Medium", "Low"]), PRIORITY_COLORS)
    with c: chart_card("m_sent", "Customer sentiment", "Tone of incoming requests", "donut", count_by(tickets, "sentiment", "Not analyzed", ["Negative", "Neutral", "Positive"]), SENTIMENT_COLORS)
    st.write("")
    d, e = st.columns([1, 2], gap="large")
    with d: chart_card("m_type", "Ticket types", "What customers ask for", "bars", count_by(tickets, "ticket_type", "Not analyzed"))
    with e:
        with st.container(key="newreq"):
            st.markdown('<p class="panel-t">Department routing</p><p class="panel-s">Send a ticket to the team that should handle it. Unrouted tickets come first.</p>', unsafe_allow_html=True)
            deps = get_all_departments()
            if deps:
                labels = {x["department_id"]: x["department_name"] for x in deps}
                cand = [t for t in tickets if t.get("department_id") is None] or tickets
                sel = st.selectbox("Ticket", [t["ticket_id"] for t in cand], format_func=lambda i: f"{i}  ·  {next(t['subject'] for t in cand if t['ticket_id'] == i)}")
                cur = next((t.get("department_id") for t in cand if t["ticket_id"] == sel), None)
                ch = st.selectbox("Department", list(labels), index=list(labels).index(cur) if cur in labels else 0, format_func=lambda x: labels[x])
                if st.button("Save routing", **stretch(st.button)):
                    set_ticket_department(sel, ch); data.refresh(); flash("success", "Routing saved", f"Ticket {sel} → {labels[ch]}."); st.rerun()
            else:
                st.caption("No departments are defined yet.")
    st.markdown('<p class="panel-t" style="margin:1.6rem 0 .8rem;font-size:1.2rem">All tickets</p>', unsafe_allow_html=True)
    n = more_button("mgr_n", total)
    st.markdown("".join(ticket_card(t, show_customer=True) for t in tickets[:n]), unsafe_allow_html=True)
