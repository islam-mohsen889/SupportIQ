"""Cached database reads. Clear after any write so statistics update immediately."""
import streamlit as st
from database.tickets import get_all_tickets, get_tickets_by_customer

@st.cache_data(ttl=60, show_spinner=False)
def all_tickets():
    return get_all_tickets()

@st.cache_data(ttl=60, show_spinner=False)
def customer_tickets(user_id):
    return get_tickets_by_customer(user_id)

def refresh():
    st.cache_data.clear()
