"""Module 10: Savings Goals tracker."""

from datetime import date, timedelta
import streamlit as st

from database.db import get_db
from services.goal_service import add_contribution, create_goal, delete_goal, list_goals
from utils.helpers import format_money, get_currency_symbol, require_login

st.set_page_config(page_title="Savings Goals — SmartSpend", page_icon="🏆", layout="wide")

user = require_login()
currency = user.get("currency", "INR")
symbol = get_currency_symbol(currency)

st.title("Savings Goals")

col_form, col_list = st.columns([1, 1.8], gap="large")

with col_form:
    st.subheader("Create Goal")
    with st.form("create_goal_form", clear_on_submit=True):
        goal_name = st.text_input("Goal name", placeholder="e.g., Buy a Laptop")
        target_amount = st.number_input(f"Target amount ({symbol})", min_value=1.0, value=50000.0, step=1000.0)
        saved_amount = st.number_input(f"Current saved amount ({symbol})", min_value=0.0, value=0.0, step=500.0)
        target_date = st.date_input("Target date", value=date.today() + timedelta(days=180))
        description = st.text_area("Description (optional)", placeholder="Why this goal matters...")

        if st.form_submit_button("Create Goal", type="primary", use_container_width=True):
            with get_db() as db:
                goal, err = create_goal(
                    db,
                    user["id"],
                    goal_name,
                    float(target_amount),
                    float(saved_amount),
                    target_date.isoformat(),
                    description,
                )
            if err:
                st.error(err)
            else:
                st.success(f"Created goal '{goal.goal_name}'.")
                st.rerun()

with col_list:
    st.subheader("Your Goals")
    with get_db() as db:
        goals = list_goals(db, user["id"])

    if not goals:
        st.info("No savings goals yet. Create your first financial goal on the left.")
    else:
        for g in goals:
            target = float(g.target_amount)
            saved = float(g.saved_amount)
            remaining = max(0.0, target - saved)
            pct = min(100.0, round((saved / target) * 100.0, 1)) if target > 0 else 0.0

            h1, h2 = st.columns([4, 1])
            with h1:
                st.markdown(f"### {g.goal_name}")
                if g.description:
                    st.caption(g.description)
            with h2:
                if st.button("Delete", key=f"del_goal_{g.id}"):
                    with get_db() as db:
                        delete_goal(db, user["id"], g.id)
                    st.rerun()

            st.progress(pct / 100.0)
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Saved", format_money(saved, currency))
            m2.metric("Remaining", format_money(remaining, currency))
            m3.metric("Target", format_money(target, currency))
            m4.metric("Completed", f"{pct}%")
            st.caption(f"Target date: {g.target_date}")

            if remaining > 0:
                u1, u2 = st.columns([2, 1])
                with u1:
                    add_amt = st.number_input(
                        f"Add contribution ({symbol})",
                        min_value=1.0,
                        value=1000.0,
                        step=500.0,
                        key=f"add_amt_{g.id}",
                    )
                with u2:
                    st.write("")
                    st.write("")
                    if st.button("Update Savings", key=f"upd_goal_{g.id}", use_container_width=True):
                        with get_db() as db:
                            ok, err = add_contribution(db, user["id"], g.id, float(add_amt))
                        if err:
                            st.error(err)
                        else:
                            st.rerun()
            st.divider()
