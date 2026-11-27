import streamlit as st


def require_role(*allowed_roles):
    """Page guard. Put it at the top of a page, e.g. user = require_role('agent', 'manager').
    Stops the page if nobody is logged in or the role is not allowed."""
    user = st.session_state.get("user")
    if not user:
        st.warning("Please login first.")
        st.stop()
    if user["role"] not in allowed_roles:
        st.error("You are not allowed to view this page.")
        st.stop()
    return user


def has_role(user, *allowed_roles):
    """Same check without Streamlit (returns True/False). Use it inside services."""
    return bool(user) and user.get("role") in allowed_roles
