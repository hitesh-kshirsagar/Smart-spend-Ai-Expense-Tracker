"""SmartSpend — AI-Powered Personal Expense Tracker (Streamlit Entry Point)."""

import streamlit as st

from config.settings import APP_NAME, APP_TAGLINE, CURRENCIES
from database.db import get_db, init_db
from services.auth_service import authenticate_user, create_demo_user, register_user
from utils.helpers import load_custom_css

st.set_page_config(
    page_title=f"{APP_NAME} — {APP_TAGLINE}",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
load_custom_css()

user = st.session_state.get("user")

if user:
    with st.sidebar:
        st.markdown(f"### {APP_NAME}")
        st.caption(f"{user['name']}\n\n{user['email']}")
        if st.button("Sign Out", use_container_width=True):
            st.session_state.pop("user", None)
            st.rerun()

    st.title(f"Welcome back, {user['name']}")
    st.write(
        "Use the left sidebar to navigate between your Dashboard, Income & Expense entry forms, "
        "Transaction History, Monthly Budgets, SmartSpend AI Assistant, Savings Goals, Reports, "
        "and Profile Settings."
    )
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("Open Dashboard", type="primary", use_container_width=True):
            st.switch_page("pages/1_Dashboard.py")
    with col2:
        if st.button("Add Expense", use_container_width=True):
            st.switch_page("pages/3_Add_Expense.py")
    with col3:
        if st.button("Add Income", use_container_width=True):
            st.switch_page("pages/2_Add_Income.py")
    with col4:
        if st.button("Ask SmartSpend AI", use_container_width=True):
            st.switch_page("pages/6_AI_Assistant.py")
else:
    st.title(APP_NAME)
    st.caption(APP_TAGLINE)

    left, right = st.columns([1.1, 1], gap="large")

    with left:
        st.subheader("Clarity over every rupee you earn, spend, and save.")
        st.write(
            "Track daily income and expenses, enforce category-wise monthly budgets with 80% alerts, "
            "plan savings goals, export CSV reports, and ask an AI financial assistant grounded "
            "directly in your real SQLite transaction records."
        )
        st.markdown(
            "- **Private Accounts:** Passwords secured with bcrypt; each user only sees their own data.\n"
            "- **Smart Categorization:** Google Gemini automatically suggests expense categories.\n"
            "- **Interactive Analytics:** Plotly charts for cash flow, weekly spend, and category share.\n"
            "- **Offline-Safe Tracking:** Manual entry always works even if the AI API is unavailable."
        )

    with right:
        tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email address", placeholder="you@example.com")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
                if submitted:
                    with get_db() as db:
                        logged_user, err = authenticate_user(db, email, password)
                    if err:
                        st.error(err)
                    else:
                        st.session_state["user"] = logged_user
                        st.switch_page("pages/1_Dashboard.py")

        with tab_register:
            with st.form("register_form"):
                name = st.text_input("Full name", placeholder="Aarav Kulkarni")
                reg_email = st.text_input("Email address", placeholder="you@example.com", key="reg_email")
                reg_pw = st.text_input("Password (min 8 chars)", type="password", key="reg_pw")
                currency_code = st.selectbox(
                    "Default currency",
                    list(CURRENCIES.keys()),
                    format_func=lambda c: CURRENCIES[c]["label"],
                    index=0,
                )
                load_sample = st.checkbox(
                    "Include sample INR transactions, budgets, and goals for demo",
                    value=True,
                )
                reg_submit = st.form_submit_button("Create Account", type="primary", use_container_width=True)
                if reg_submit:
                    with get_db() as db:
                        created_user, err = register_user(
                            db, name, reg_email, reg_pw, currency_code, load_sample
                        )
                    if err:
                        st.error(err)
                    else:
                        st.session_state["user"] = created_user
                        st.switch_page("pages/1_Dashboard.py")

        st.divider()
        if st.button("Continue as Demo User", use_container_width=True):
            with get_db() as db:
                demo_user = create_demo_user(db)
            st.session_state["user"] = demo_user
            st.switch_page("pages/1_Dashboard.py")
        st.caption("Creates an isolated demo workspace pre-loaded with sample Indian Rupee data.")
