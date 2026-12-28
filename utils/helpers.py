"""Formatting, CSS loading, and Streamlit session helpers."""

import html
from pathlib import Path
import streamlit as st
from config.settings import CURRENCIES, MONTH_NAMES


def get_currency_symbol(currency_code: str = "INR") -> str:
    return CURRENCIES.get(currency_code, CURRENCIES["INR"])["symbol"]


def format_money(amount: float, currency_code: str = "INR", signed: bool = False) -> str:
    symbol = get_currency_symbol(currency_code)
    abs_val = abs(float(amount or 0.0))
    formatted = f"{abs_val:,.2f}" if abs_val % 1 != 0 else f"{int(abs_val):,}"
    if signed:
        if amount > 0:
            return f"+{symbol}{formatted}"
        if amount < 0:
            return f"-{symbol}{formatted}"
    elif amount < 0:
        return f"-{symbol}{formatted}"
    return f"{symbol}{formatted}"


def load_custom_css() -> None:
    css_path = Path(__file__).resolve().parent.parent / "assets" / "style.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_metric_card(
    label: str,
    value: str,
    subtext: str = "",
    tone: str = "default",
    theme: str = "dark",
) -> None:
    card_cls = "metric-card-light" if theme == "light" else "metric-card"
    tone_cls = ""
    if tone == "income":
        tone_cls = "metric-income"
    elif tone == "expense":
        tone_cls = "metric-expense"
    elif tone == "ai":
        tone_cls = "metric-ai"

    safe_label = html.escape(label)
    safe_value = html.escape(value)
    safe_sub = html.escape(subtext)
    sub_html = f'<div class="metric-sub">{safe_sub}</div>' if safe_sub else ""
    st.markdown(
        f"""
        <div class="{card_cls}">
          <div class="metric-label">{safe_label}</div>
          <div class="metric-value {tone_cls}">{safe_value}</div>
          {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def require_login() -> dict:
    """Block unauthenticated visitors from viewing protected multipage screens."""
    load_custom_css()
    user = st.session_state.get("user")
    if not user:
        st.warning("Please sign in on the main SmartSpend page first.")
        if st.button("Go to Sign In"):
            st.switch_page("app.py")
        st.stop()
    return user


def period_selector(default_year: int | None = None, default_month: int | None = None) -> tuple[int, int]:
    """Sidebar month & year selector shared across dashboard, budgets, and reports."""
    from datetime import date

    today = date.today()
    cur_year = default_year or st.session_state.get("selected_year", today.year)
    cur_month = default_month or st.session_state.get("selected_month", today.month)

    years = list(range(today.year - 3, today.year + 2))
    year_idx = years.index(cur_year) if cur_year in years else years.index(today.year)

    with st.sidebar:
        st.markdown("### Selected Period")
        month_name = st.selectbox("Month", MONTH_NAMES, index=cur_month - 1, key="period_month_box")
        year = st.selectbox("Year", years, index=year_idx, key="period_year_box")
        month = MONTH_NAMES.index(month_name) + 1
        st.session_state["selected_month"] = month
        st.session_state["selected_year"] = year
        return year, month


def sanitize_csv_cell(value: object) -> str:
    """Prevent spreadsheet formula injection in downloaded CSV files."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text
