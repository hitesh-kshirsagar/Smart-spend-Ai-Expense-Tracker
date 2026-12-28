"""Module 12: User Profile, Currency, Theme, Password & Logout."""

import streamlit as st

from config.settings import CURRENCIES
from database.db import get_db
from services.auth_service import change_password, update_profile
from utils.helpers import require_login
from utils.sample_data import seed_sample_data_for_user

st.set_page_config(page_title="Profile & Settings — SmartSpend", page_icon="⚙️", layout="wide")

user = require_login()

st.title("Profile & Settings")

col1, col2 = st.columns(2, gap="large")

with col1:
    st.subheader("Account Preferences")
    with st.form("profile_form"):
        name = st.text_input("Full name", value=user["name"])
        email = st.text_input("Email address", value=user["email"])
        currency_keys = list(CURRENCIES.keys())
        cur_idx = currency_keys.index(user["currency"]) if user["currency"] in currency_keys else 0
        currency = st.selectbox(
            "Default currency",
            currency_keys,
            index=cur_idx,
            format_func=lambda c: CURRENCIES[c]["label"],
        )
        theme = st.selectbox(
            "Card & chart theme",
            ["dark", "light"],
            index=0 if user.get("theme", "dark") == "dark" else 1,
            format_func=lambda t: t.capitalize(),
        )

        if st.form_submit_button("Save Preferences", type="primary", use_container_width=True):
            with get_db() as db:
                updated, err = update_profile(db, user["id"], name, email, currency, theme)
            if err:
                st.error(err)
            else:
                st.session_state["user"] = updated
                st.success("Profile preferences updated.")
                st.rerun()

with col2:
    st.subheader("Change Password")
    with st.form("password_form", clear_on_submit=True):
        current_pw = st.text_input("Current password", type="password")
        new_pw = st.text_input("New password (min 8 chars)", type="password")
        confirm_pw = st.text_input("Confirm new password", type="password")

        if st.form_submit_button("Update Password", use_container_width=True):
            if new_pw != confirm_pw:
                st.error("New password and confirmation do not match.")
            else:
                with get_db() as db:
                    ok, err = change_password(db, user["id"], current_pw, new_pw)
                if not ok:
                    st.error(err)
                else:
                    st.success("Password updated successfully.")

st.divider()
st.subheader("Demo & Session")
b1, b2, _ = st.columns([1.2, 1, 2])
with b1:
    if st.button("Load Sample INR Data", use_container_width=True):
        with get_db() as db:
            inserted = seed_sample_data_for_user(db, user["id"])
        st.success(f"Added {inserted} sample transactions, budgets, and goals.")
with b2:
    if st.button("Sign Out", type="secondary", use_container_width=True):
        st.session_state.pop("user", None)
        st.switch_page("app.py")
