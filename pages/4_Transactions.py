"""Module 5: Searchable, filterable, editable Transaction History."""

from datetime import date
import pandas as pd
import streamlit as st

from config.settings import EXPENSE_CATEGORIES, INCOME_SOURCES, PAYMENT_METHODS
from database.db import get_db
from services.expense_service import delete_transaction, list_transactions, update_transaction
from services.report_service import dataframe_to_safe_csv
from utils.helpers import format_money, require_login

st.set_page_config(page_title="Transactions — SmartSpend", page_icon="🧾", layout="wide")

user = require_login()
currency = user.get("currency", "INR")

st.title("Transaction History")

f1, f2, f3, f4 = st.columns([2, 1, 1, 1])
with f1:
    search = st.text_input("Search", placeholder="Description, category, payment method...")
with f2:
    tx_type = st.selectbox("Type", ["all", "income", "expense"], format_func=lambda x: x.capitalize())
with f3:
    cat_choices = ["All"] + sorted(set(EXPENSE_CATEGORIES + INCOME_SOURCES))
    category = st.selectbox("Category", cat_choices)
with f4:
    sort_by = st.selectbox(
        "Sort by",
        ["date_desc", "date_asc", "amount_desc", "amount_asc"],
        format_func=lambda s: {
            "date_desc": "Newest first",
            "date_asc": "Oldest first",
            "amount_desc": "Highest amount",
            "amount_asc": "Lowest amount",
        }[s],
    )

d1, d2 = st.columns(2)
with d1:
    use_start = st.checkbox("Filter from date")
    start_date = st.date_input("Start date", value=date.today().replace(day=1)).isoformat() if use_start else ""
with d2:
    use_end = st.checkbox("Filter to date")
    end_date = st.date_input("End date", value=date.today()).isoformat() if use_end else ""

with get_db() as db:
    rows = list_transactions(db, user["id"], search, tx_type, category, start_date, end_date, sort_by)

if not rows:
    st.info("No matching transactions found.")
    st.stop()

export_df = pd.DataFrame(
    [
        {
            "ID": r.id,
            "Date": r.transaction_date,
            "Type": r.transaction_type,
            "Description": r.description,
            "Category": r.category,
            "Payment Method": r.payment_method,
            "Amount": round(float(r.amount), 2),
            "Notes": r.notes,
        }
        for r in rows
    ]
)

st.download_button(
    "Download Filtered CSV",
    data=dataframe_to_safe_csv(export_df.drop(columns=["ID"])),
    file_name=f"smartspend-transactions-{date.today().isoformat()}.csv",
    mime="text/csv",
)

st.dataframe(
    export_df.assign(
        Amount=export_df.apply(
            lambda r: format_money(r["Amount"] if r["Type"] == "income" else -r["Amount"], currency, signed=True),
            axis=1,
        )
    ),
    use_container_width=True,
    hide_index=True,
)

st.divider()
st.subheader("Edit or Delete Transaction")
tx_map = {f"#{r.id} · {r.transaction_date} · {r.description} ({format_money(r.amount, currency)})": r for r in rows}
selected_label = st.selectbox("Select transaction", list(tx_map.keys()))
selected = tx_map[selected_label]

with st.form("edit_tx_form"):
    ec1, ec2 = st.columns(2)
    with ec1:
        new_type = st.selectbox("Type", ["expense", "income"], index=0 if selected.transaction_type == "expense" else 1)
        new_amount = st.number_input("Amount", min_value=0.01, value=float(selected.amount), step=10.0)
        new_desc = st.text_input("Description", value=selected.description)
    with ec2:
        allowed = INCOME_SOURCES if new_type == "income" else EXPENSE_CATEGORIES
        c_idx = allowed.index(selected.category) if selected.category in allowed else 0
        new_cat = st.selectbox("Category / Source", allowed, index=c_idx)
        pm_idx = PAYMENT_METHODS.index(selected.payment_method) if selected.payment_method in PAYMENT_METHODS else 0
        new_pm = st.selectbox("Payment method", PAYMENT_METHODS, index=pm_idx)
        new_date = st.date_input("Date", value=date.fromisoformat(selected.transaction_date))
    new_notes = st.text_area("Notes", value=selected.notes)

    b1, b2 = st.columns(2)
    with b1:
        save_btn = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
    with b2:
        del_btn = st.form_submit_button("Delete Transaction", use_container_width=True)

    if save_btn:
        with get_db() as db:
            ok, err = update_transaction(
                db,
                user["id"],
                selected.id,
                new_type,
                float(new_amount),
                new_desc,
                new_cat,
                new_pm,
                new_date.isoformat(),
                new_notes,
            )
        if not ok:
            st.error(err)
        else:
            st.success("Transaction updated.")
            st.rerun()

    if del_btn:
        with get_db() as db:
            delete_transaction(db, user["id"], selected.id)
        st.success("Transaction deleted.")
        st.rerun()
