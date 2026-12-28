"""Module 4 & 6: Add Expense with optional Google Gemini AI auto-categorization."""

from datetime import date
import pandas as pd
import streamlit as st

from ai.categorizer import categorize_expense
from config.settings import EXPENSE_CATEGORIES, PAYMENT_METHODS
from database.db import get_db
from services.expense_service import add_expense, list_transactions
from utils.helpers import format_money, get_currency_symbol, require_login

st.set_page_config(page_title="Add Expense — SmartSpend", page_icon="💸", layout="wide")

user = require_login()
currency = user.get("currency", "INR")
symbol = get_currency_symbol(currency)

st.title("Add Expense")
st.caption("Track daily spending. Use Gemini AI to suggest the best category or pick one manually.")

if "ai_expense_cat" not in st.session_state:
    st.session_state["ai_expense_cat"] = EXPENSE_CATEGORIES[0]
if "ai_expense_reason" not in st.session_state:
    st.session_state["ai_expense_reason"] = ""
if "ai_expense_flag" not in st.session_state:
    st.session_state["ai_expense_flag"] = False

col_form, col_recent = st.columns([1.2, 1], gap="large")

with col_form:
    c1, c2 = st.columns(2)
    with c1:
        amount = st.number_input(f"Expense amount ({symbol})", min_value=0.0, step=50.0, value=0.0)
    with c2:
        tx_date = st.date_input("Date", value=date.today())

    d_col, btn_col = st.columns([2.2, 1])
    with d_col:
        description = st.text_input("Description", placeholder="e.g., Domino's Pizza, Petrol")
    with btn_col:
        st.write("")
        st.write("")
        if st.button("Suggest Category (AI)", use_container_width=True):
            with st.spinner("Analyzing with Gemini..."):
                result, err = categorize_expense(description, amount if amount > 0 else None)
            if err:
                st.warning(err)
            elif result:
                st.session_state["ai_expense_cat"] = result["category"]
                st.session_state["ai_expense_reason"] = result["reason"]
                st.session_state["ai_expense_flag"] = True

    if st.session_state["ai_expense_reason"]:
        st.info(
            f"AI Suggested: **{st.session_state['ai_expense_cat']}** — "
            f"{st.session_state['ai_expense_reason']}"
        )

    default_idx = EXPENSE_CATEGORIES.index(st.session_state["ai_expense_cat"])
    category = st.selectbox("Category (you can override AI)", EXPENSE_CATEGORIES, index=default_idx)
    payment_method = st.selectbox("Payment method", PAYMENT_METHODS)
    notes = st.text_area("Notes (optional)", placeholder="Receipt note, merchant detail...")

    if st.button("Save Expense", type="primary", use_container_width=True):
        if amount <= 0:
            st.error("Please enter an expense amount greater than zero.")
        else:
            ai_used = st.session_state["ai_expense_flag"] and category == st.session_state["ai_expense_cat"]
            with get_db() as db:
                tx, err = add_expense(
                    db,
                    user["id"],
                    float(amount),
                    description,
                    category,
                    tx_date.isoformat(),
                    payment_method,
                    notes,
                    ai_suggested=ai_used,
                )
            if err:
                st.error(err)
            else:
                st.success(f"Saved expense of {format_money(tx.amount, currency)} under {tx.category}.")
                st.session_state["ai_expense_reason"] = ""
                st.session_state["ai_expense_flag"] = False

with col_recent:
    st.subheader("Recent Expense Entries")
    with get_db() as db:
        rows = list_transactions(db, user["id"], tx_type="expense")[:8]
    if not rows:
        st.caption("No expenses recorded yet.")
    else:
        df = pd.DataFrame(
            [
                {
                    "Date": r.transaction_date,
                    "Description": r.description,
                    "Category": r.category,
                    "Amount": format_money(r.amount, currency),
                }
                for r in rows
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
