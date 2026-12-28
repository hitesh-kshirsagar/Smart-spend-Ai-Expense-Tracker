"""Module 8: Interactive SmartSpend AI Financial Assistant."""

import streamlit as st

from ai.assistant import ask_financial_assistant, clear_chat_history, get_chat_history
from config.settings import MONTH_NAMES
from database.db import get_db
from utils.helpers import period_selector, require_login

st.set_page_config(page_title="SmartSpend AI — Assistant", page_icon="🤖", layout="wide")

user = require_login()
year, month = period_selector()
period_label = f"{MONTH_NAMES[month - 1]} {year}"
currency = user.get("currency", "INR")

head_col, clear_col = st.columns([4, 1])
with head_col:
    st.title("SmartSpend AI Assistant")
    st.caption(f"Grounded in your verified {period_label} SQLite records ({currency}).")
with clear_col:
    st.write("")
    if st.button("Clear Chat", use_container_width=True):
        with get_db() as db:
            clear_chat_history(db, user["id"])
        st.rerun()

suggested = [
    "How much did I spend this month?",
    "What is my highest expense category?",
    "How much money did I save?",
    "Compare my previous month with this month.",
    "Give me a practical saving plan.",
    "Where am I spending too much money?",
]

st.write("Suggested questions:")
s_cols = st.columns(3)
queued_prompt = None
for idx, q in enumerate(suggested):
    if s_cols[idx % 3].button(q, use_container_width=True, key=f"sug_{idx}"):
        queued_prompt = q

with get_db() as db:
    history = get_chat_history(db, user["id"])

for msg in history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

chat_input = st.chat_input(f"Ask SmartSpend AI about your {period_label} finances...")
prompt = queued_prompt or chat_input

if prompt:
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Analyzing your verified financial summary..."):
            with get_db() as db:
                answer, err = ask_financial_assistant(db, user["id"], prompt, year, month, currency)
        if err:
            st.warning(err)
        elif answer:
            st.markdown(answer)
            st.rerun()
