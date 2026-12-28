"""Monthly budget management service."""

from sqlalchemy import select
from sqlalchemy.orm import Session
from database.models import Budget
from utils.calculations import get_budget_statuses
from utils.validators import validate_amount, validate_category


def upsert_budget(
    db: Session, user_id: int, category: str, monthly_limit: float, month: int, year: int
) -> tuple[list[dict], str]:
    if not validate_category("expense", category):
        return [], "Invalid expense category."
    ok, err = validate_amount(monthly_limit)
    if not ok:
        return [], err

    existing = db.scalar(
        select(Budget).where(
            Budget.user_id == user_id,
            Budget.category == category,
            Budget.month == month,
            Budget.year == year,
        )
    )
    if existing:
        existing.monthly_limit = round(float(monthly_limit), 2)
    else:
        db.add(
            Budget(
                user_id=user_id,
                category=category,
                monthly_limit=round(float(monthly_limit), 2),
                month=month,
                year=year,
            )
        )
    db.commit()
    return get_budget_statuses(db, user_id, year, month), ""


def delete_budget(db: Session, user_id: int, budget_id: int) -> bool:
    budget = db.scalar(select(Budget).where(Budget.id == budget_id, Budget.user_id == user_id))
    if not budget:
        return False
    db.delete(budget)
    db.commit()
    return True
