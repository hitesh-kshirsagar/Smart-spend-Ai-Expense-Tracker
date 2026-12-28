"""Module 2: Interactive Financial Dashboard with Plotly charts & AI Insights."""

import html
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import func, select

from ai.analyzer import generate_and_save_insights, list_insights
from config.settings import CATEGORY_COLORS, MONTH_NAMES
from database.db import get_db
from database.models import Transaction
from utils.calculations import (
    get_budget_statuses,
    get_category_breakdown,
    get_monthly_totals,
    month_bounds,
    pct_change,
    previous_month,
)
from utils.helpers import format_money, period_selector, render_metric_card, require_login
from utils.sample_data import seed_sample_data_for_user

st.set_page_config(page_title="Dashboard — SmartSpend", page_icon="📊", layout="wide")

user = require_login()
year, month = period_selector()
period_label = f"{MONTH_NAMES[month - 1]} {year}"
currency = user.get("currency", "INR")
theme = user.get("theme", "dark")
plotly_tpl = "plotly_dark" if theme == "dark" else "plotly_white"

st.title(f"Dashboard — {period_label}")

with get_db() as db:
    total_any = db.scalar(select(func.count()).select_from(Transaction).where(Transaction.user_id == user["id"])) or 0
    if total_any == 0:
        st.info("No transactions found yet. Add your first income/expense or load sample INR data to explore.")
        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("Add Income", type="primary"):
                st.switch_page("pages/2_Add_Income.py")
        with c2:
            if st.button("Add Expense"):
                st.switch_page("pages/3_Add_Expense.py")
        with c3:
            if st.button("Load Sample Data"):
                seed_sample_data_for_user(db, user["id"])
                st.rerun()
        st.stop()

    start, end, days_in_month = month_bounds(year, month)
    cur = get_monthly_totals(db, user["id"], year, month)
    prev_y, prev_m = previous_month(year, month)
    prv = get_monthly_totals(db, user["id"], prev_y, prev_m)

    inc_delta = pct_change(cur["income"], prv["income"])
    exp_delta = pct_change(cur["expenses"], prv["expenses"])

    # 6-month series
    monthly_rows = []
    for offset in range(-5, 1):
        tot_m = (year * 12 + (month - 1)) + offset
        my, mm = tot_m // 12, (tot_m % 12) + 1
        mt = get_monthly_totals(db, user["id"], my, mm)
        monthly_rows.append(
            {
                "Month": f"{MONTH_NAMES[mm - 1][:3]} {str(my)[2:]}",
                "Income": mt["income"],
                "Expenses": mt["expenses"],
            }
        )

    cat_data = get_category_breakdown(db, user["id"], start, end)

    month_tx = db.scalars(
        select(Transaction)
        .where(
            Transaction.user_id == user["id"],
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
    ).all()

    budgets = get_budget_statuses(db, user["id"], year, month)
    insights = list_insights(db, user["id"], year, month)

# KPI Row
k1, k2, k3, k4 = st.columns(4)
with k1:
    sub = f"{inc_delta:+.1f}% vs last month" if inc_delta is not None else "No income last month"
    render_metric_card("Total Income", format_money(cur["income"], currency), sub, tone="income", theme=theme)
with k2:
    sub = f"{exp_delta:+.1f}% vs last month" if exp_delta is not None else "No expenses last month"
    render_metric_card("Total Expenses", format_money(cur["expenses"], currency), sub, tone="expense", theme=theme)
with k3:
    render_metric_card(
        "Available Balance",
        format_money(cur["balance"], currency),
        f"{cur['count']} transactions",
        tone="default",
        theme=theme,
    )
with k4:
    render_metric_card(
        "Monthly Savings",
        format_money(cur["savings"], currency),
        f"{cur['savings_rate']}% savings rate",
        tone="income",
        theme=theme,
    )

st.write("")

# Charts Row 1
col_bar, col_pie = st.columns([1.6, 1], gap="large")
with col_bar:
    st.subheader("Monthly Income vs Expenses")
    mdf = pd.DataFrame(monthly_rows)
    fig_bar = go.Figure(
        data=[
            go.Bar(name="Income", x=mdf["Month"], y=mdf["Income"], marker_color="#10B981"),
            go.Bar(name="Expenses", x=mdf["Month"], y=mdf["Expenses"], marker_color="#EF4444"),
        ]
    )
    fig_bar.update_layout(barmode="group", template=plotly_tpl, height=340, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig_bar, use_container_width=True)

with col_pie:
    st.subheader("Category-wise Expenses")
    if not cat_data:
        st.caption(f"No expenses recorded for {period_label}.")
    else:
        cdf = pd.DataFrame(cat_data)
        fig_pie = px.pie(
            cdf,
            values="amount",
            names="category",
            hole=0.5,
            color="category",
            color_discrete_map=CATEGORY_COLORS,
            template=plotly_tpl,
        )
        fig_pie.update_layout(height=340, margin=dict(t=20, b=20, l=10, r=10))
        st.plotly_chart(fig_pie, use_container_width=True)

# Weekly Chart & AI Insights
col_week, col_ai = st.columns([1, 1], gap="large")
with col_week:
    st.subheader("Weekly Spending")
    buckets = [
        ("Week 1", 1, 7),
        ("Week 2", 8, 14),
        ("Week 3", 15, 21),
        ("Week 4", 22, 28),
    ]
    if days_in_month > 28:
        buckets.append(("Week 5", 29, days_in_month))
    weekly_rows = []
    for label, lo, hi in buckets:
        spent = sum(
            float(t.amount)
            for t in month_tx
            if t.transaction_type == "expense" and lo <= int(t.transaction_date[8:10]) <= hi
        )
        weekly_rows.append({"Week": label, "Expenses": round(spent, 2)})
    wdf = pd.DataFrame(weekly_rows)
    fig_week = px.bar(wdf, x="Week", y="Expenses", template=plotly_tpl, color_discrete_sequence=["#3B82F6"])
    fig_week.update_layout(height=300, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig_week, use_container_width=True)

with col_ai:
    ai_head, ai_btn = st.columns([2, 1])
    with ai_head:
        st.subheader("AI Financial Insights")
    with ai_btn:
        if st.button("Refresh Insights", use_container_width=True):
            with get_db() as db:
                new_items, err = generate_and_save_insights(db, user["id"], year, month, currency)
            if err:
                st.warning(err)
            else:
                insights = new_items
                st.rerun()

    if not insights:
        st.caption("Click **Refresh Insights** to analyze your monthly spending with Google Gemini.")
    else:
        for item in insights:
            safe_type = html.escape(item["insight_type"].capitalize())
            safe_text = html.escape(item["insight"])
            st.markdown(
                f'<div class="insight-item"><div class="insight-tag">{safe_type}</div><div>{safe_text}</div></div>',
                unsafe_allow_html=True,
            )

# Budget Progress & Recent Transactions
col_bud, col_rec = st.columns([1, 1.4], gap="large")
with col_bud:
    st.subheader("Budget Progress")
    if not budgets:
        st.caption(f"No monthly budgets set for {period_label}.")
    else:
        for b in budgets:
            pct = min(100.0, float(b["percent_used"])) / 100.0
            st.write(
                f"**{b['category']}** — {format_money(b['spent'], currency)} / {format_money(b['monthly_limit'], currency)}"
            )
            st.progress(pct)
            if b["status"] == "exceeded":
                st.error(f"Exceeded budget: {b['percent_used']}% used.")
            elif b["status"] == "warning":
                st.warning(f"You have used {b['percent_used']}% of your {b['category'].lower()} budget.")
            else:
                st.caption(f"{b['percent_used']}% used · {format_money(b['remaining'], currency)} left")

with col_rec:
    st.subheader("Recent Transactions")
    if not month_tx:
        st.caption(f"No transactions in {period_label}.")
    else:
        rec_df = pd.DataFrame(
            [
                {
                    "Date": t.transaction_date,
                    "Description": t.description,
                    "Category": t.category,
                    "Type": t.transaction_type.capitalize(),
                    "Amount": format_money(
                        t.amount if t.transaction_type == "income" else -t.amount,
                        currency,
                        signed=True,
                    ),
                }
                for t in month_tx[:8]
            ]
        )
        st.dataframe(rec_df, use_container_width=True, hide_index=True)
