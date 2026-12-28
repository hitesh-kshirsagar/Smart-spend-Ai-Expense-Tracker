"""Reporting & CSV export service using Pandas."""

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from config.settings import MONTH_NAMES
from database.models import Transaction
from utils.calculations import get_category_breakdown, get_monthly_totals, month_bounds
from utils.helpers import sanitize_csv_cell


def build_report_dataframes(
    db: Session, user_id: int, period: str, year: int, month: int
) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return summary dict + (series_df, category_df, raw_df)."""
    if period == "yearly":
        start, end = f"{year:04d}-01-01", f"{year:04d}-12-31"
        days = 365
    else:
        start, end, days = month_bounds(year, month)

    rows = db.scalars(
        select(Transaction)
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .order_by(Transaction.transaction_date.asc())
    ).all()

    raw_records = [
        {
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
    raw_df = pd.DataFrame(raw_records)

    income = sum(r["Amount"] for r in raw_records if r["Type"] == "income")
    expenses = sum(r["Amount"] for r in raw_records if r["Type"] == "expense")
    net = round(income - expenses, 2)
    savings_rate = round((net / income) * 100.0, 1) if income > 0 else 0.0

    summary = {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "net": net,
        "savings_rate": savings_rate,
        "count": len(raw_records),
    }

    series_rows: list[dict] = []
    if period == "daily":
        for day in range(1, days + 1):
            d_str = f"{year:04d}-{month:02d}-{day:02d}"
            d_inc = sum(r["Amount"] for r in raw_records if r["Date"] == d_str and r["Type"] == "income")
            d_exp = sum(r["Amount"] for r in raw_records if r["Date"] == d_str and r["Type"] == "expense")
            series_rows.append({"Period": str(day), "Income": round(d_inc, 2), "Expenses": round(d_exp, 2)})
    elif period == "weekly":
        buckets = [("W1 (1–7)", 1, 7), ("W2 (8–14)", 8, 14), ("W3 (15–21)", 15, 21), ("W4 (22–28)", 22, 28)]
        if days > 28:
            buckets.append((f"W5 (29–{days})", 29, days))
        for label, lo, hi in buckets:
            w_inc = sum(r["Amount"] for r in raw_records if lo <= int(r["Date"][8:10]) <= hi and r["Type"] == "income")
            w_exp = sum(r["Amount"] for r in raw_records if lo <= int(r["Date"][8:10]) <= hi and r["Type"] == "expense")
            series_rows.append({"Period": label, "Income": round(w_inc, 2), "Expenses": round(w_exp, 2)})
    elif period == "monthly":
        for offset in range(-5, 1):
            total = (year * 12 + (month - 1)) + offset
            y, m = total // 12, (total % 12) + 1
            totals = get_monthly_totals(db, user_id, y, m)
            series_rows.append(
                {
                    "Period": f"{MONTH_NAMES[m - 1][:3]} {str(y)[2:]}",
                    "Income": totals["income"],
                    "Expenses": totals["expenses"],
                }
            )
    else:
        for m in range(1, 13):
            totals = get_monthly_totals(db, user_id, year, m)
            series_rows.append({"Period": MONTH_NAMES[m - 1][:3], "Income": totals["income"], "Expenses": totals["expenses"]})

    series_df = pd.DataFrame(series_rows)
    category_df = pd.DataFrame(get_category_breakdown(db, user_id, start, end))
    return summary, series_df, category_df, raw_df


def dataframe_to_safe_csv(df: pd.DataFrame) -> bytes:
    if df.empty:
        return b""
    safe_df = df.copy()
    for col in safe_df.columns:
        safe_df[col] = safe_df[col].map(sanitize_csv_cell)
    return safe_df.to_csv(index=False).encode("utf-8")
