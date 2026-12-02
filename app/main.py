from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from database.seed import seed
from app.theme import apply_theme
from app.ui import brand, ROBOT, show_flash, stretch, esc
from app.views.login_page import render_login
from app.views.customer import render_customer
from app.views.agent import render_agent
from app.views.manager import render_manager

st.set_page_config(page_title="SupportIQ | AI Support Intelligence", page_icon="🎫", layout="wide", initial_sidebar_state="collapsed")

@st.cache_resource
def _boot():
    seed()          # create tables + demo accounts once per server start, not on every click
    import threading
    from src.ai_service import warm_up
    threading.Thread(target=warm_up, daemon=True).start()   # load the AI models in the background
    return True
_boot()
apply_theme()

def go(view):          # used as a button callback: state changes BEFORE the rerun, so one render per click
    st.session_state["view"] = view

def sign_out():
    st.session_state.clear()

user = st.session_state.get("user")
view = st.session_state.get("view") or ("workspace" if user else "home")
if view == "login" and user: view = "workspace"

# ---------------------------------------------------------------- top navigation
links = [("Home", "home"), ("Workspace", "workspace"), ("Profile", "profile")] if user else [("Home", "home"), ("About", "about"), ("Contact", "contact")]
with st.container(key="topnav"):
    brand_col, _, *nav_cols, act = st.columns([2.2, 1.1, 1, 1.2, 1, 1.3])
    brand_col.markdown(brand(), unsafe_allow_html=True)
    for col, (label, target) in zip(nav_cols, links):
        col.button(label, key=f"nav_{target}", on_click=go, args=(target,), type="primary" if view == target else "secondary", **stretch(st.button))
    if user: act.button("Sign out", key="nav_logout", on_click=sign_out, **stretch(st.button))
    else:    act.button("Sign in", key="nav_login", on_click=go, args=("login",), **stretch(st.button))

show_flash()

ROLE_COPY = {
    "customer": ("CUSTOMER SPACE", "Welcome back, {name}.", "Raise a request, follow its progress, and keep every conversation in one place."),
    "agent":    ("AGENT WORKSPACE", "Good to see you, {name}.", "Your queue is live. Review what the AI flagged and move each case forward."),
    "manager":  ("MANAGEMENT OVERVIEW", "Welcome, {name}. Here is the full picture.", "Track volume, urgency and customer sentiment across every team."),
}

if view == "login" and not user:
    render_login()
elif view == "about":
    st.markdown('<div class="greet"><div class="k">THE INTELLIGENCE BEHIND EVERY RESPONSE</div><h1>Support that sees beyond the ticket.</h1><p>SupportIQ analyzes customer requests to help teams understand the issue, recognize urgency, and respond with better context.</p></div>', unsafe_allow_html=True)
    st.markdown("""<div class="features"><div class="fcard"><div class="k">CLASSIFY</div><h3>Understand what each customer needs</h3><p>Every request is sorted into a clear type.</p></div>
<div class="fcard"><div class="k">PRIORITIZE</div><h3>Surface urgency</h3><p>AI-assisted signals show what needs attention first.</p></div>
<div class="fcard"><div class="k">UNDERSTAND</div><h3>Recognize the tone</h3><p>Sentiment adds context to every message.</p></div></div>""", unsafe_allow_html=True)
elif view == "contact":
    st.markdown('<div class="greet"><div class="k">LET’S MAKE SUPPORT BETTER</div><h1>Every conversation starts somewhere.</h1><p>For support requests, sign in to your customer workspace and submit a ticket. Your request and its progress stay in one place.</p></div>', unsafe_allow_html=True)
elif view == "profile" and user:
    initials = "".join(p[0] for p in user.get("name", "U").split()[:2]).upper()
    st.markdown(f'<div class="greet"><div class="k">YOUR ACCOUNT</div><h1>Profile</h1></div><div class="profile"><div class="avatar">{esc(initials)}</div><h2 style="margin:0">{esc(user.get("name"))}</h2><p style="color:var(--muted);margin:.2rem 0 1rem">{esc(user.get("email"))}</p><span class="chip">{esc(user.get("role","").title())}</span><p style="color:var(--muted);margin:1rem 0 0;font-size:.85rem">Account ID {esc(user.get("user_id"))}</p></div>', unsafe_allow_html=True)
elif user:
    role = user.get("role")
    kicker, title, sub = ROLE_COPY.get(role, ROLE_COPY["customer"])
    st.markdown(f'<div class="greet"><div class="k">{kicker}</div><h1>{esc(title.format(name=user.get("name","")))}</h1><p>{sub}</p></div>', unsafe_allow_html=True)
    {"customer": render_customer, "agent": render_agent, "manager": render_manager}.get(role, lambda u: st.error("Unknown account role."))(user)
else:
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.markdown(f"""<div class="robot-stage">{ROBOT}<span class="spark a">✦</span><span class="spark b">✦</span>
<div class="glass-tag"><b>Ticket in hand, insight in seconds</b>Type, urgency and sentiment, read for you.</div></div>""", unsafe_allow_html=True)
    with right:
        st.markdown("""<div class="hero-copy"><div style="color:var(--amber);font-weight:700;font-size:.8rem;letter-spacing:.06em">CUSTOMER SUPPORT INTELLIGENCE PLATFORM</div>
<h1 style="margin-top:.8rem">Every message has a story.</h1><p>Transform customer conversations into intelligent decisions. Classify every request, recognize its urgency, and understand the sentiment behind it, all in one support workspace.</p></div>""", unsafe_allow_html=True)
        st.button("Enter SupportIQ", key="hero_enter", on_click=go, args=("login",), type="primary")
    st.markdown("""<div class="features">
<div class="fcard"><div class="viz scan"><i></i><i></i><i></i></div><div class="k" style="margin-top:1.1rem">01 / UNDERSTAND</div><h3>Read between the lines</h3><p>AI-powered ticket classification helps reveal what customers really need.</p></div>
<div class="fcard"><div class="viz bars"><i></i><i></i><i></i><i></i><i></i></div><div class="k" style="margin-top:1.1rem">02 / PRIORITIZE</div><h3>Know what matters now</h3><p>Priority prediction helps teams focus attention where it is needed.</p></div>
<div class="fcard"><div class="viz chat"><div class="b"><i></i><i></i><i></i></div><span class="face">🙂</span></div><div class="k" style="margin-top:1.1rem">03 / RESPOND</div><h3>Make every response count</h3><p>Sentiment insights give support teams more context for every interaction.</p></div></div>
<div class="tagline">Intelligence in every interaction.</div><p style="color:var(--muted);margin-top:.3rem">Built to connect customer experience with meaningful support operations.</p>""", unsafe_allow_html=True)
