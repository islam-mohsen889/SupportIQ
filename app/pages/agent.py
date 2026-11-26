"""
Agent Dashboard page for SupportIQ.

Displays assigned tickets, stats, and ticket actions through agent_service.

"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]  # project root, so `services` is importable
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import pandas as pd
import streamlit as st

from services import agent_service as svc
STATUS_ICON = {"Pending": "🟡", "In Progress": "🔵", "Resolved": "🟢"}
PRIORITY_ICON = {"critical": "🔴", "urgent": "🔴", "high": "🔴", "medium": "🟠", "low": "🟢"}
SENTIMENT_ICON = {"negative": "😠", "neutral": "😐", "positive": "🙂"}
ACTION_LABEL = {
    "ticket_created": "Ticket created",
    "assignment": "Assigned",
    "assignment_accepted": "Assignment accepted",
    "assignment_rejected": "Assignment rejected",
    "status_change": "Status changed",
    "resolution_note": "Resolution note",
}


# --------------------------------------------------------------------------- #
# ADAPTER 
# --------------------------------------------------------------------------- #
def get_current_agent() -> dict | None:
    """
    ASSUMPTION: Person 1's login stores a dict in st.session_state["user"] with
    id (or user_id), name (or username) and role. Change ONLY this function if theirs differs.
    The role is re-verified in the backend on every call, so this is not a security boundary.
    """
    user = st.session_state.get("user")
    if isinstance(user, dict):
        uid = user.get("id", user.get("user_id"))
        role = str(user.get("role", "")).lower()
        if role != "agent":
            st.error("Access denied: this page is for support agents only.")
            st.stop()
        return {"id": uid, "name": user.get("name") or user.get("username") or f"Agent {uid}"}

    if svc.is_demo_mode():  # DEMO ONLY: simulated login
        if not svc.demo_db_exists():
            with st.spinner("Building demo database from the cleaned dataset..."):
                svc.bootstrap_demo_db()
        agents = svc.list_demo_agents()
        choice = st.sidebar.selectbox("Demo login (simulated)", agents, format_func=lambda a: a["name"])
        return {"id": choice["id"], "name": choice["name"]}

    st.warning("Please log in first.")
    st.stop()


# --------------------------------------------------------------------------- #
# small helpers
# --------------------------------------------------------------------------- #
def _flash(kind: str, message: str) -> None:
    st.session_state["agent_flash"] = (kind, message)
    st.rerun()


def _show_flash() -> None:
    msg = st.session_state.pop("agent_flash", None)
    if msg:
        getattr(st, msg[0])(msg[1])


def _fmt_time(value) -> str:
    return str(value)[:16] if value else "-"


def _badge(icons: dict, value) -> str:
    return f"{icons.get(str(value or '').lower(), icons.get(value, '⚪'))} {value or '-'}"


def _guarded(fn, *args, success: str, **kwargs) -> None:
    """Runs a service call; shows its error message in the UI instead of crashing."""
    try:
        fn(*args, **kwargs)
    except svc.AgentServiceError as exc:
        st.error(str(exc))
    else:
        _flash("success", success)


# --------------------------------------------------------------------------- #
# Dashboard tab
# --------------------------------------------------------------------------- #
def render_dashboard(agent: dict) -> None:
    stats = svc.get_agent_dashboard_stats(agent["id"])
    workflow = svc.supports_assignment_workflow()

    cols = st.columns(5 if workflow else 4)
    cols[0].metric("Total assigned", stats["total"])
    cols[1].metric("🟡 Pending", stats["pending"])
    cols[2].metric("🔵 In progress", stats["in_progress"])
    cols[3].metric("🟢 Resolved", stats["resolved"])
    if workflow:
        cols[4].metric("Awaiting your response", stats["awaiting_response"])

    c1, c2, c3 = st.columns(3)
    c1.metric("Resolution rate", f"{stats['resolution_rate']}%")
    c2.metric("Open high-priority", stats["open_high_priority"])
    avg = stats["avg_resolution_hours"]
    c3.metric("Avg. time to resolve", f"{avg} h" if avg is not None else "-")

    if not stats["total"]:
        st.info("No tickets are assigned to you yet.")
        return

    st.divider()
    g1, g2, g3 = st.columns(3)
    for col, title, key in ((g1, "By status", "by_status"), (g2, "By priority", "by_priority"),
                            (g3, "By category", "by_category")):
        with col:
            st.caption(title)
            st.bar_chart(pd.Series(stats[key], name="Tickets"))

    if stats["by_sentiment"]:
        st.caption("By customer sentiment")
        st.bar_chart(pd.Series(stats["by_sentiment"], name="Tickets"), horizontal=True)

    st.subheader("Recent activity")
    recent = pd.DataFrame(stats["recent_activity"])
    if not recent.empty:
        recent["Action"] = recent["action"].map(lambda a: ACTION_LABEL.get(a, a))
        recent["Change"] = recent.apply(
            lambda r: f"{r['old_value']} → {r['new_value']}" if r["old_value"] and r["new_value"] else "", axis=1)
        recent["When"] = recent["created_at"].map(_fmt_time)
        st.dataframe(recent[["When", "ticket_id", "Action", "Change", "actor_name"]].rename(
            columns={"ticket_id": "Ticket", "actor_name": "By"}), hide_index=True)


# --------------------------------------------------------------------------- #
# Tickets tab
# --------------------------------------------------------------------------- #
def render_tickets(agent: dict) -> None:
    options = svc.get_filter_options(agent["id"])
    f1, f2, f3, f4 = st.columns([2, 1, 1, 1])
    search = f1.text_input("Search", placeholder="Ticket ID (e.g. 42) or keywords", key="agent_search")
    statuses = f2.multiselect("Status", options["statuses"], key="agent_f_status")
    priorities = f3.multiselect("Priority", options["priorities"], key="agent_f_priority")
    categories = f4.multiselect("Category", options["categories"], key="agent_f_category")

    tickets = svc.list_agent_tickets(agent["id"], search=search, statuses=statuses,
                                     priorities=priorities, categories=categories)
    st.caption(f"{len(tickets)} ticket(s) shown")
    if not tickets:
        st.info("No tickets match your search/filters.")
        return

    table = pd.DataFrame(tickets)
    view = pd.DataFrame({
        "ID": table["id"],
        "Subject": table["subject"],
        "Customer": table["customer_name"],
        "Category": table["category"],
        "Priority": table["priority"].map(lambda v: _badge(PRIORITY_ICON, v)),
        "Status": table["status"].map(lambda v: _badge(STATUS_ICON, v)),
        "Assignment": table["assignment_status"].fillna(""),
        "Updated": table["updated_at"].map(_fmt_time),
    })
    st.dataframe(view, hide_index=True, height=320)

    ids = [t["id"] for t in tickets]
    labels = {t["id"]: f"#{t['id']} · {t['subject'][:70]} · {t['status']}" for t in tickets}
    selected = st.selectbox("Open ticket", ids, index=None, placeholder="Select a ticket to view details",
                            format_func=lambda i: labels[i], key="agent_selected_ticket")
    if selected is not None:
        st.divider()
        render_ticket_details(agent, selected)


def render_ticket_details(agent: dict, ticket_id: int) -> None:
    try:
        d = svc.get_ticket_details(agent["id"], ticket_id)
    except svc.AgentServiceError as exc:  # includes PermissionDenied from the backend
        st.error(str(exc))
        return

    t, customer, ai = d["ticket"], d["customer"], d["ai_prediction"]
    st.subheader(f"Ticket #{t['id']} — {t['subject']}")

    left, right = st.columns([3, 2])
    with left:
        m1, m2, m3, m4 = st.columns(4)
        m1.markdown(f"**Status**  \n{_badge(STATUS_ICON, svc._status_or_raw(t['status']))}")
        m2.markdown(f"**Priority**  \n{_badge(PRIORITY_ICON, t['priority'])}")
        sentiment = t.get("sentiment") or (ai or {}).get("predicted_sentiment")
        m3.markdown(f"**Sentiment**  \n{_badge(SENTIMENT_ICON, sentiment)}")
        m4.markdown(f"**Category**  \n{t['category'] or '-'}")
        if t.get("ticket_type"):
            st.markdown(f"**Ticket type:** {t['ticket_type']}")
        st.markdown("**Description**")
        st.text_area("Description", t["description"] or "", height=180, disabled=True,
                     label_visibility="collapsed", key=f"desc_{ticket_id}")
        if t.get("resolution_notes"):
            st.markdown("**Current resolution note**")
            st.success(t["resolution_notes"])

    with right:
        with st.container(border=True):
            st.markdown("**👤 Customer**")
            if customer:
                st.write(f"{customer['name']}  \n{customer['email'] or ''}  \nCustomer ID: {customer['id']}")
            else:
                st.caption("Customer record not found.")
            st.caption(f"Created: {_fmt_time(t['created_at'])}  |  Updated: {_fmt_time(t['updated_at'])}")
        with st.container(border=True):
            st.markdown("**🤖 AI prediction**")
            render_ai_prediction(t, ai)

    st.markdown("### Actions")
    if d["awaiting_response"]:
        render_assignment_response(agent, ticket_id)
    else:
        a1, a2 = st.columns(2)
        with a1:
            render_status_form(agent, ticket_id, svc._status_or_raw(t["status"]))
        with a2:
            render_resolution_form(agent, ticket_id)

    st.markdown("### Activity history")
    if d["history"]:
        hist = pd.DataFrame(d["history"])
        hist["Action"] = hist["action"].map(lambda a: ACTION_LABEL.get(a, a))
        hist["Change"] = hist.apply(
            lambda r: f"{r['old_value']} → {r['new_value']}" if r["old_value"] and r["new_value"] else "", axis=1)
        hist["When"] = hist["created_at"].map(_fmt_time)
        st.dataframe(hist[["When", "Action", "Change", "note", "actor_name"]].rename(
            columns={"note": "Note", "actor_name": "By"}), hide_index=True)
    else:
        st.caption("No activity recorded yet.")


def render_ai_prediction(ticket: dict, ai: dict | None) -> None:
    if not ai:
        st.caption("No AI prediction available for this ticket yet.")
        return
    rows = []
    for label, pred_key, actual in (("Type", "predicted_type", ticket.get("ticket_type")),
                                    ("Category", "predicted_category", ticket.get("category")),
                                    ("Priority", "predicted_priority", ticket.get("priority")),
                                    ("Sentiment", "predicted_sentiment", ticket.get("sentiment"))):
        if ai.get(pred_key):
            same = actual and str(actual).lower() == str(ai[pred_key]).lower()
            rows.append({"Field": label, "Predicted": ai[pred_key], "Matches ticket": "✅" if same else ("⚠️" if actual else "")})
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True)
    if ai.get("confidence") is not None:
        st.progress(min(max(float(ai["confidence"]), 0.0), 1.0), text=f"Confidence {float(ai['confidence']):.0%}")
    if ai.get("model_name"):
        st.caption(f"Model: {ai['model_name']}")


def render_assignment_response(agent: dict, ticket_id: int) -> None:
    st.info("This ticket was assigned to you and is waiting for your response.")
    with st.form(f"assign_{ticket_id}"):
        reason = st.text_area("Reason (required only when rejecting)", key=f"reject_reason_{ticket_id}")
        c1, c2 = st.columns(2)
        accept = c1.form_submit_button("✅ Accept assignment", type="primary")
        reject = c2.form_submit_button("❌ Reject assignment")
    if accept:
        _guarded(svc.respond_to_assignment, agent["id"], ticket_id, True, reason, success="Assignment accepted.")
    if reject:
        _guarded(svc.respond_to_assignment, agent["id"], ticket_id, False, reason,
                 success="Assignment rejected. The ticket was returned to the unassigned pool.")


def render_status_form(agent: dict, ticket_id: int, current: str) -> None:
    with st.form(f"status_{ticket_id}"):
        st.markdown("**Update status**")
        index = svc.STATUSES.index(current) if current in svc.STATUSES else 0
        new_status = st.selectbox("New status", svc.STATUSES, index=index)
        note = st.text_area("Note (required to resolve if no resolution note exists)", key=f"status_note_{ticket_id}")
        submitted = st.form_submit_button("Save status")
    if submitted:
        _guarded(svc.update_ticket_status, agent["id"], ticket_id, new_status, note,
                 success=f"Status updated to {new_status}.")


def render_resolution_form(agent: dict, ticket_id: int) -> None:
    with st.form(f"resolution_{ticket_id}"):
        st.markdown("**Resolution note / response**")
        note = st.text_area("Note", key=f"res_note_{ticket_id}")
        resolve = st.checkbox("Also mark ticket as Resolved")
        submitted = st.form_submit_button("Save note")
    if submitted:
        _guarded(svc.add_resolution_note, agent["id"], ticket_id, note, resolve,
                 success="Resolution note saved." + (" Ticket marked as Resolved." if resolve else ""))


# --------------------------------------------------------------------------- #
# page entry point
# --------------------------------------------------------------------------- #
def render_agent_page() -> None:
    st.title("🎧 Agent Dashboard")
    agent = get_current_agent()

    problems = svc.verify_schema()
    if problems:
        st.error("The database does not match what the Agent Module expects (see REQUIRED_SCHEMA in "
                 "services/agent_service.py):")
        for p in problems:
            st.write(f"- {p}")
        st.stop()

    with st.sidebar:
        st.markdown(f"**Logged in as:** {agent['name']}")
        if svc.is_demo_mode():
            st.warning("DEMO MODE: separate demo database with synthetic data.")
            if st.button("Rebuild demo data"):
                svc.bootstrap_demo_db(force=True)
                st.rerun()

    _show_flash()
    tab_dash, tab_tickets = st.tabs(["📊 Dashboard", "🎫 My Tickets"])
    with tab_dash:
        render_dashboard(agent)
    with tab_tickets:
        render_tickets(agent)


if __name__ == "__main__":  # Streamlit executes page scripts as __main__
    try:
        st.set_page_config(page_title="SupportIQ - Agent", page_icon="🎧", layout="wide")
    except Exception:  # already set by the main app
        pass
    render_agent_page()
