import streamlit as st
import streamlit.components.v1 as components
from auth.login import login_user
from auth.register import register_customer
from app.ui import toast, flash, stretch

# Stops the browser from offering to save / "change" passwords on these fields as far as the page can.
_JS = """<script>
const d=window.parent.document;
function fix(){d.querySelectorAll('input').forEach(i=>{i.setAttribute('autocomplete',i.type==='password'?'new-password':'off')})}
fix(); if(!window.parent.__siqObs){window.parent.__siqObs=new MutationObserver(fix);window.parent.__siqObs.observe(d.body,{childList:true,subtree:true});}
</script>"""

def _switch(mode):
    st.session_state["auth_mode"] = mode

def render_login():
    mode = st.session_state.get("auth_mode", "login")
    left, right = st.columns([1, 1], gap="large")
    with left:
        if mode == "login":
            st.markdown('<div class="auth-left"><h1>Welcome<br>back</h1></div>', unsafe_allow_html=True)
            with st.container(key="authswitch"):
                st.button("New here? Create an account", key="to_reg", on_click=_switch, args=("register",))
            lead = "Sign in to follow your requests, review the AI-assisted queue, or see the full support picture."
        else:
            st.markdown('<div class="auth-left"><h1>Create<br>new account</h1></div>', unsafe_allow_html=True)
            with st.container(key="authswitch"):
                st.button("Already registered? Login", key="to_login", on_click=_switch, args=("login",))
            lead = "Customer accounts let you raise a request and follow every update in one place."
        st.markdown(f'<div class="auth-left" style="padding-top:0"><div class="rule"></div><p class="lead">{lead}</p></div>', unsafe_allow_html=True)
    with right:
        with st.container(key="authcard"):
            if mode == "login":
                st.markdown("<h2>Login</h2>", unsafe_allow_html=True)
                with st.form("supportiq_login", clear_on_submit=False):
                    email = st.text_input("Email", placeholder="name@example.com")
                    password = st.text_input("Password", type="password", placeholder="Your password")
                    go = st.form_submit_button("Enter SupportIQ")
                if go:
                    if not email.strip() or not password:
                        toast("info", "Missing details", "Enter both your email and password.")
                    else:
                        acc = login_user(email, password)
                        if acc:
                            st.session_state.update(user=acc, view="workspace")
                            flash("success", "Signed in", f"Welcome back, {acc['name']}.")
                            st.rerun()
                        toast("error", "Sign-in failed", "The email or password is incorrect. Check them and try again.")
            else:
                st.markdown("<h2>Sign up</h2>", unsafe_allow_html=True)
                with st.form("supportiq_register", clear_on_submit=False):
                    name = st.text_input("Name", placeholder="Your full name")
                    email = st.text_input("Email", placeholder="name@example.com", key="register_email")
                    password = st.text_input("Password", type="password", placeholder="At least 6 characters", key="register_password")
                    confirm = st.text_input("Confirm password", type="password", placeholder="Re-enter your password", key="register_confirm")
                    go = st.form_submit_button("Create account")
                if go:
                    if password != confirm:
                        toast("error", "Passwords do not match", "Type the same password in both fields.")
                    else:
                        ok, msg = register_customer(name, email, password)
                        if ok:
                            st.session_state["auth_mode"] = "login"
                            flash("success", "Account created", "You can sign in now.")
                            st.rerun()
                        toast("error", "Could not create account", msg)
    components.html(_JS, height=0)
