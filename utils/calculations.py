"""Pure SQLAlchemy + Pandas financial calculation helpers."""

import calendar
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from config.settings import MONTH_NAMES
from database.models import Budget, SavingsGoal, Transaction


def month_bounds(year: int, month: int) -> tuple[str, str, int]:
    days = calendar.monthrange(year, month)[1]
    start = f"{year:04d}-{month:02d}-01"
    end = f"{year:04d}-{month:02d}-{days:02d}"
    return start, end, days


def previous_month(year: int, month: int) -> tuple[int, int]:
    if month == 1:
        return year - 1, 12
    return year, month - 1


def pct_change(current: float, previous: float) -> float | None:
    if previous <= 0:
        return 100.0 if current > 0 else None
    return round(((current - previous) / previous) * 100.0, 1)


def get_monthly_totals(db: Session, user_id: int, year: int, month: int) -> dict:
    start, end, _ = month_bounds(year, month)
    rows = db.execute(
        select(Transaction.transaction_type, func.coalesce(func.sum(Transaction.amount), 0.0), func.count())
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by(Transaction.transaction_type)
    ).all()

    income = 0.0
    expenses = 0.0
    tx_count = 0
    for tx_type, total, cnt in rows:
        tx_count += int(cnt)
        if tx_type == "income":
            income = round(float(total), 2)
        elif tx_type == "expense":
            expenses = round(float(total), 2)

    balance = round(income - expenses, 2)
    monthly_savings = round(max(0.0, balance), 2)
    savings_rate = round((balance / income) * 100.0, 1) if income > 0 else 0.0

    return {
        "income": income,
        "expenses": expenses,
        "balance": balance,
        "savings": monthly_savings,
        "savings_rate": savings_rate,
        "count": tx_count,
    }


def get_category_breakdown(db: Session, user_id: int, start_date: str, end_date: str) -> list[dict]:
    rows = db.execute(
        select(
            Transaction.category,
            func.coalesce(func.sum(Transaction.amount), 0.0).label("total"),
            func.count().label("cnt"),
        )
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_type == "expense",
            Transaction.transaction_date >= start_date,
            Transaction.transaction_date <= end_date,
        )
        .group_by(Transaction.category)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()

    grand_total = sum(float(r.total) for r in rows)
    return [
        {
            "category": r.category,
            "amount": round(float(r.total), 2),
            "percentage": round((float(r.total) / grand_total) * 100.0, 1) if grand_total > 0 else 0.0,
            "count": int(r.cnt),
        }
        for r in rows
    ]


def get_budget_statuses(db: Session, user_id: int, year: int, month: int) -> list[dict]:
    start, end, _ = month_bounds(year, month)
    budgets = db.scalars(
        select(Budget)
        .where(Budget.user_id == user_id, Budget.year == year, Budget.month == month)
        .order_by(Budget.category.asc())
    ).all()

    results = []
    for b in budgets:
        spent = db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
                Transaction.user_id == user_id,
                Transaction.transaction_type == "expense",
                Transaction.category == b.category,
                Transaction.transaction_date >= start,
                Transaction.transaction_date <= end,
            )
        ) or 0.0
        spent = round(float(spent), 2)
        limit_val = round(float(b.monthly_limit), 2)
        remaining = round(limit_val - spent, 2)
        pct = round((spent / limit_val) * 100.0, 1) if limit_val > 0 else 0.0
        status = "exceeded" if pct > 100 else "warning" if pct >= 80 else "ok"

        results.append(
            {
                "id": b.id,
                "category": b.category,
                "monthly_limit": limit_val,
                "spent": spent,
                "remaining": remaining,
                "percent_used": pct,
                "status": status,
            }
        )
    return results


def build_financial_snapshot(db: Session, user_id: int, year: int, month: int, currency_code: str) -> dict:
    """Build an anonymized, verified SQL-derived summary to send to Gemini."""
    start, end, _ = month_bounds(year, month)
    prev_y, prev_m = previous_month(year, month)
    prev_start, prev_end, _ = month_bounds(prev_y, prev_m)

    cur_totals = get_monthly_totals(db, user_id, year, month)
    prev_totals = get_monthly_totals(db, user_id, prev_y, prev_m)
    cur_categories = get_category_breakdown(db, user_id, start, end)
    prev_categories = get_category_breakdown(db, user_id, prev_start, prev_end)
    budgets = get_budget_statuses(db, user_id, year, month)

    goals = db.scalars(
        select(SavingsGoal).where(SavingsGoal.user_id == user_id).order_by(SavingsGoal.target_date.asc())
    ).all()

    recent_tx = db.scalars(
        select(Transaction)
        .where(
            Transaction.user_id == user_id,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        .limit(15)
    ).all()

    return {
        "currency": currency_code,
        "selected_month": f"{MONTH_NAMES[month - 1]} {year}",
        "previous_month": f"{MONTH_NAMES[prev_m - 1]} {prev_y}",
        "current_month_totals": cur_totals,
        "previous_month_totals": prev_totals,
        "month_over_month_changes": {
            "income_change_pct": pct_change(cur_totals["income"], prev_totals["income"]),
            "expense_change_pct": pct_change(cur_totals["expenses"], prev_totals["expenses"]),
        },
        "current_month_expenses_by_category": cur_categories,
        "previous_month_expenses_by_category": prev_categories,
        "monthly_budgets": budgets,
        "savings_goals": [
            {
                "goal_name": g.goal_name,
                "target_amount": round(float(g.target_amount), 2),
                "saved_amount": round(float(g.saved_amount), 2),
                "remaining_amount": round(max(0.0, float(g.target_amount) - float(g.saved_amount)), 2),
                "target_date": g.target_date,
            }
            for g in goals
        ],
        "recent_transactions": [
            {
                "date": t.transaction_date,
                "type": t.transaction_type,
                "description": t.description,
                "category": t.category,
                "amount": round(float(t.amount), 2),
                "payment_method": t.payment_method,
            }
            for t in recent_tx
        ],
    }
