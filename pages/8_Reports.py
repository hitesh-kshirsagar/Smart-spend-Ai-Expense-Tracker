"""Module 11: Financial Reports, Plotly Analytics & CSV Export."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config.settings import CATEGORY_COLORS, MONTH_NAMES
from database.db import get_db
from services.report_service import build_report_dataframes, dataframe_to_safe_csv
from utils.helpers import format_money, period_selector, render_metric_card, require_login

st.set_page_config(page_title="Reports — SmartSpend", page_icon="📈", layout="wide")

user = require_login()
year, month = period_selector()
currency = user.get("currency", "INR")
theme = user.get("theme", "dark")
plotly_tpl = "plotly_dark" if theme == "dark" else "plotly_white"

st.title("Reports & Analytics")

period = st.radio(
    "Report period",
    ["daily", "weekly", "monthly", "yearly"],
    horizontal=True,
    index=2,
    format_func=lambda x: x.capitalize(),
)

period_label = f"Year {year}" if period == "yearly" else f"{MONTH_NAMES[month - 1]} {year}"

with get_db() as db:
    summary, series_df, category_df, raw_df = build_report_dataframes(db, user["id"], period, year, month)

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_metric_card(f"Income ({period_label})", format_money(summary["income"], currency), tone="income", theme=theme)
with k2:
    render_metric_card(f"Expenses ({period_label})", format_money(summary["expenses"], currency), tone="expense", theme=theme)
with k3:
    render_metric_card("Net Savings", format_money(summary["net"], currency), tone="default", theme=theme)
with k4:
    render_metric_card("Savings Rate", f"{summary['savings_rate']}%", f"{summary['count']} entries", theme=theme)

st.write("")
if not raw_df.empty:
    st.download_button(
        f"Download {period.capitalize()} CSV Report",
        data=dataframe_to_safe_csv(raw_df),
        file_name=f"smartspend-{period}-report-{year}-{month:02d}.csv",
        mime="text/csv",
        type="primary",
    )

col_chart, col_cat = st.columns([1.6, 1], gap="large")
with col_chart:
    st.subheader(f"{period.capitalize()} Income vs Expense Comparison")
    fig = go.Figure(
        data=[
            go.Bar(name="Income", x=series_df["Period"], y=series_df["Income"], marker_color="#10B981"),
            go.Bar(name="Expenses", x=series_df["Period"], y=series_df["Expenses"], marker_color="#EF4444"),
        ]
    )
    fig.update_layout(barmode="group", template=plotly_tpl, height=380, margin=dict(t=20, b=20, l=20, r=20))
    st.plotly_chart(fig, use_container_width=True)

with col_cat:
    st.subheader("Category-wise Analysis")
    if category_df.empty:
        st.caption("No expenses recorded in this period.")
    else:
        fig_pie = px.pie(
            category_df,
            values="amount",
            names="category",
            hole=0.5,
            color="category",
            color_discrete_map=CATEGORY_COLORS,
            template=plotly_tpl,
        )
        fig_pie.update_layout(height=300, margin=dict(t=10, b=10, l=10, r=10))
        st.plotly_chart(fig_pie, use_container_width=True)
        st.dataframe(category_df, use_container_width=True, hide_index=True)

st.subheader("Transactions in Report")
if raw_df.empty:
    st.info("No records found for the selected report period.")
else:
    st.dataframe(raw_df, use_container_width=True, hide_index=True)
