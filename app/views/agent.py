import streamlit as st
from services import agent_service as svc
from app import data
from services.agent_service import AgentServiceError
from src.ai_service import TYPES, PRIORITIES, SENTIMENTS
from app.ui import (esc, toast, flash, stat, ticket_card, chips, timeline, chart_card, count_by, status_filter, more_button,
                    stretch, STATUS_COLORS, PRIORITY_COLORS, SENTIMENT_COLORS)

STATUSES = ["Open", "In Progress", "Pending", "Resolved", "Closed"]

def _idx(options, value):
    return options.index(value) if value in options else 0

def render_agent(user):
    aid = user["user_id"]
    all_rows = data.all_tickets()
    sc = count_by(all_rows, "status", "Unknown")
    stats = {"total": len(all_rows), "open": sc.get("Open", 0), "pending": sc.get("Pending", 0), "in_progress": sc.get("In Progress", 0),
             "resolved": sc.get("Resolved", 0), "closed": sc.get("Closed", 0)}
    cols = st.columns(6)
    for c, (label, key, color) in zip(cols, [("All tickets", "total", "#B45309"), ("Open", "open", "#B45309"), ("Pending", "pending", "#D97706"), ("In progress", "in_progress", "#CA8A04"), ("Resolved", "resolved", "#4F8A63"), ("Closed", "closed", "#78716C")]):
        c.markdown(stat(label, stats[key], color), unsafe_allow_html=True)
    st.write("")
    t_queue, t_ins = st.tabs(["◈  Ticket queue", "✧  Workload insights"])
    with t_queue:
        _queue(aid, all_rows)
    with t_ins:
        _insights(all_rows)

@st.fragment
def _queue(aid, all_rows):
    if not all_rows:
        st.info("No tickets yet. New requests appear here as soon as customers submit them."); return
    by_id = {r["ticket_id"]: r for r in all_rows}
    with st.container(key="finder"):
        pick = st.selectbox("Find a ticket", list(by_id), index=None, key="agent_find",
                            placeholder="Type a ticket number, subject or customer name…",
                            format_func=lambda i: f"{i}  ·  {by_id[i]['subject']}  ·  {by_id[i].get('name','')}")
        chosen = status_filter(sorted({r["status"] for r in all_rows if r.get("status")}), "agent_status")
    if not pick:
        rows = [r for r in all_rows if not chosen or r["status"] in chosen]
        if not rows: st.info("No tickets match this filter.")
        n = more_button("agent_n", len(rows))
        st.markdown("".join(ticket_card(r, show_customer=True) for r in rows[:n]), unsafe_allow_html=True)
        st.caption("Pick a ticket above to read it, review the AI result and update its status.")
        return
    _detail(aid, pick)

@st.fragment
def _insights(all_rows):
    a, b, c = st.columns(3, gap="large")
    with a: chart_card("a_status", "Status mix", "All tickets in the queue", "donut", count_by(all_rows, "status", "Unknown", list(STATUS_COLORS)), STATUS_COLORS)
    with b: chart_card("a_prio", "Priority", "AI-suggested urgency", "bars", count_by(all_rows, "predicted_priority", "Not analyzed", ["High", "Medium", "Low"]), PRIORITY_COLORS)
    with c: chart_card("a_sent", "Sentiment", "Customer tone", "donut", count_by(all_rows, "sentiment", "Not analyzed", ["Negative", "Neutral", "Positive"]), SENTIMENT_COLORS)

def _detail(aid, tid):
    d = svc.get_ticket_details(aid, tid); t, cust = d["ticket"], d["customer"]
    with st.container(key="detail"):
        st.markdown(f"### Ticket {tid} · {esc(t['subject'])}")
        st.markdown(f'<div style="display:flex;gap:.4rem;flex-wrap:wrap;margin:.2rem 0 1rem">{chips(t)}</div>', unsafe_allow_html=True)
        left, right = st.columns([1.3, 1], gap="large")
        with left:
            st.markdown('<p class="panel-t">Customer message</p>', unsafe_allow_html=True)
            st.write(t["description"])
            st.caption(f"{cust['name'] if cust else 'Unknown customer'} · {cust['email'] if cust else ''} · {t.get('channel') or 'No channel'}")
        with right:
            st.markdown('<p class="panel-t">AI assessment</p>', unsafe_allow_html=True)
            if t.get("predicted_priority"):
                reviewed = t.get("model_version") == "agent-review"
                conf = t.get("confidence")
                a, b = st.columns(2); a.markdown(stat("Type", t.get("ticket_type") or "—"), unsafe_allow_html=True); b.markdown(stat("Priority", t.get("predicted_priority") or "—"), unsafe_allow_html=True)
                st.write("")
                a, b = st.columns(2); a.markdown(stat("Sentiment", t.get("sentiment") or "Not analyzed"), unsafe_allow_html=True)
                b.markdown(stat("Confidence", "Agent reviewed" if reviewed else (f"{conf:.0%}" if conf is not None else "—")), unsafe_allow_html=True)
                st.caption(f"Source: {'confirmed by an agent' if reviewed else (t.get('model_version') or 'AI models')}")
            else:
                st.caption("This ticket has no AI result yet.")
            if st.button("Re-run AI analysis" if t.get("predicted_priority") else "Run AI analysis", key=f"run_ai_{tid}"):
                try: svc.run_ai(aid, tid); data.refresh(); flash("success", "AI analysis updated", f"Ticket {tid} was analysed again."); st.rerun()
                except AgentServiceError as e: toast("error", "Analysis failed", str(e))
    st.write("")
    c1, c2 = st.columns(2, gap="large")
    with c1, st.container(key="aireview"):
        st.markdown('<p class="panel-t">Review the AI result</p><p class="panel-s">Confirm or correct what the models predicted. Your version is saved in the history.</p>', unsafe_allow_html=True)
        with st.form(f"review_{tid}"):
            ty = st.selectbox("Type", TYPES, index=_idx(TYPES, t.get("ticket_type")))
            pr = st.selectbox("Priority", PRIORITIES, index=_idx(PRIORITIES, t.get("predicted_priority")))
            se = st.selectbox("Sentiment", SENTIMENTS, index=_idx(SENTIMENTS, (t.get("sentiment") or "").title()))
            ok = st.form_submit_button("Save review", **stretch(st.form_submit_button))
        if ok:
            svc.review_ai(aid, tid, ty, pr, se); data.refresh(); flash("success", "Review saved", "The ticket now shows your confirmed values."); st.rerun()
    with c2, st.container(key="newreq"):
        st.markdown('<p class="panel-t">Update status</p><p class="panel-s">Move the case forward and leave a short note.</p>', unsafe_allow_html=True)
        with st.form(f"update_{tid}"):
            ns = st.selectbox("Status", STATUSES, index=_idx(STATUSES, t["status"]))
            note = st.text_area("Internal note", placeholder="What action was taken?", height=90)
            save = st.form_submit_button("Save update", **stretch(st.form_submit_button))
        if save:
            try: svc.update_status(aid, tid, ns, note); data.refresh(); flash("success", "Ticket updated", f"Ticket {tid} is now {ns}."); st.rerun()
            except Exception as e: toast("error", "Update failed", str(e))
    if d["history"]:
        st.markdown('<p class="panel-t" style="margin-top:1.4rem">Activity history</p>', unsafe_allow_html=True)
        st.markdown(timeline(d["history"]), unsafe_allow_html=True)
