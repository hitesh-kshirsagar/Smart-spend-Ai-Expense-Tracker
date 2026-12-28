"""Module 3: Add Income entry page."""

from datetime import date
import pandas as pd
import streamlit as st

from config.settings import INCOME_SOURCES, PAYMENT_METHODS
from database.db import get_db
from services.income_service import add_income, list_income
from utils.helpers import format_money, get_currency_symbol, require_login

st.set_page_config(page_title="Add Income — SmartSpend", page_icon="💰", layout="wide")

user = require_login()
currency = user.get("currency", "INR")
symbol = get_currency_symbol(currency)

st.title("Add Income")
st.caption("Record salary, freelancing, business revenue, investments, or other income.")

col_form, col_recent = st.columns([1.2, 1], gap="large")

with col_form:
    with st.form("add_income_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        with c1:
            amount = st.number_input(f"Income amount ({symbol})", min_value=0.01, step=100.0, value=None)
        with c2:
            tx_date = st.date_input("Date", value=date.today())

        source = st.selectbox("Income source", INCOME_SOURCES)
        description = st.text_input("Description", placeholder="e.g., Monthly Salary, Freelance Project")
        payment_method = st.selectbox("Payment method", PAYMENT_METHODS)
        notes = st.text_area("Notes (optional)", placeholder="Invoice number, client note, etc.")

        submitted = st.form_submit_button("Save Income", type="primary", use_container_width=True)
        if submitted:
            if not amount:
                st.error("Please enter an amount greater than zero.")
            else:
                with get_db() as db:
                    tx, err = add_income(
                        db,
                        user["id"],
                        float(amount),
                        source,
                        tx_date.isoformat(),
                        description,
                        payment_method,
                        notes,
                    )
                if err:
                    st.error(err)
                else:
                    st.success(f"Saved income of {format_money(tx.amount, currency)} under {tx.category}.")

with col_recent:
    st.subheader("Recent Income Entries")
    with get_db() as db:
        rows = list_income(db, user["id"], limit=8)
    if not rows:
        st.caption("No income records saved yet.")
    else:
        df = pd.DataFrame(
            [
                {
                    "Date": r.transaction_date,
                    "Description": r.description,
                    "Source": r.category,
                    "Amount": format_money(r.amount, currency),
                }
                for r in rows
            ]
        )
        st.dataframe(df, use_container_width=True, hide_index=True)
