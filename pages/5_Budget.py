"""Module 7: Monthly Budget Management with 80% warning & exceeded alerts."""

import streamlit as st

from config.settings import EXPENSE_CATEGORIES, MONTH_NAMES
from database.db import get_db
from services.budget_service import delete_budget, upsert_budget
from utils.calculations import get_budget_statuses
from utils.helpers import format_money, get_currency_symbol, period_selector, require_login

st.set_page_config(page_title="Budgets — SmartSpend", page_icon="🎯", layout="wide")

user = require_login()
year, month = period_selector()
period_label = f"{MONTH_NAMES[month - 1]} {year}"
currency = user.get("currency", "INR")
symbol = get_currency_symbol(currency)

st.title(f"Monthly Budgets — {period_label}")

col_form, col_list = st.columns([1, 1.8], gap="large")

with col_form:
    st.subheader("Set Category Budget")
    with st.form("budget_form"):
        category = st.selectbox("Category", EXPENSE_CATEGORIES)
        monthly_limit = st.number_input(f"Monthly limit ({symbol})", min_value=1.0, value=5000.0, step=500.0)
        submitted = st.form_submit_button("Save Budget", type="primary", use_container_width=True)
        if submitted:
            with get_db() as db:
                _, err = upsert_budget(db, user["id"], category, float(monthly_limit), month, year)
            if err:
                st.error(err)
            else:
                st.success(f"Saved {category} budget for {period_label}.")
                st.rerun()

with col_list:
    st.subheader(f"Active Budgets ({period_label})")
    with get_db() as db:
        budgets = get_budget_statuses(db, user["id"], year, month)

    if not budgets:
        st.info("No budgets configured for this month yet.")
    else:
        for b in budgets:
            c1, c2 = st.columns([4, 1])
            with c1:
                st.markdown(f"### {b['category']}")
                st.write(
                    f"Spent **{format_money(b['spent'], currency)}** of "
                    f"**{format_money(b['monthly_limit'], currency)}**"
                )
            with c2:
                st.write("")
                if st.button("Delete", key=f"del_budget_{b['id']}"):
                    with get_db() as db:
                        delete_budget(db, user["id"], b["id"])
                    st.rerun()

            st.progress(min(100.0, float(b["percent_used"])) / 100.0)

            if b["status"] == "exceeded":
                st.error(
                    f"Exceeded budget! You have used {b['percent_used']}% of your {b['category'].lower()} budget "
                    f"({format_money(abs(b['remaining']), currency)} over)."
                )
            elif b["status"] == "warning":
                st.warning(
                    f"You have used {b['percent_used']}% of your {b['category'].lower()} budget. "
                    f"Remaining: {format_money(b['remaining'], currency)}."
                )
            else:
                st.success(
                    f"{b['percent_used']}% used · Remaining: {format_money(b['remaining'], currency)}."
                )
            st.divider()
