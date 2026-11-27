import sys
from pathlib import Path

# Make the project root importable so `database` and `auth` can be found.
sys.path.append(str(Path(__file__).resolve().parents[2]))

import streamlit as st
from database.seed import seed
from auth.login import login_user
from auth.register import register_customer

seed()  # create tables, departments and demo accounts if missing

st.set_page_config(page_title="SupportIQ", page_icon="🎧")
st.title("SupportIQ")

# st.session_state remembers the logged-in user between reruns.
user = st.session_state.get("user")

if user:
    st.success(f"Logged in as {user['name']} ({user['role']})")
    if st.button("Logout"):
        st.session_state.clear()
        st.rerun()
else:
    tab_login, tab_register = st.tabs(["Login", "Register"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
        if submitted:
            found = login_user(email, password)
            if found:
                st.session_state["user"] = found  # keep the user for other pages
                st.rerun()
            else:
                st.error("Wrong email or password.")
        st.caption("Demo accounts: customer@test.com / agent@test.com / manager@test.com (password: 123456)")

    with tab_register:
        with st.form("register_form"):
            name = st.text_input("Full name")
            r_email = st.text_input("Email", key="r_email")
            r_pass = st.text_input("Password", type="password", key="r_pass")
            reg = st.form_submit_button("Create account")
        if reg:
            ok, msg = register_customer(name, r_email, r_pass)
            (st.success if ok else st.error)(msg)
