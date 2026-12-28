"""Income CRUD service strictly scoped to the authenticated user."""

from sqlalchemy import select
from sqlalchemy.orm import Session
from database.models import Transaction
from utils.validators import validate_amount, validate_category, validate_payment_method


def add_income(
    db: Session,
    user_id: int,
    amount: float,
    source: str,
    tx_date: str,
    description: str,
    payment_method: str,
    notes: str = "",
) -> tuple[Transaction | None, str]:
    ok, err = validate_amount(amount)
    if not ok:
        return None, err
    if not validate_category("income", source):
        return None, "Invalid income source."
    if not validate_payment_method(payment_method):
        return None, "Invalid payment method."
    if len(description.strip()) < 2:
        return None, "Please enter a short description."

    tx = Transaction(
        user_id=user_id,
        transaction_type="income",
        amount=round(float(amount), 2),
        description=description.strip(),
        category=source,
        payment_method=payment_method,
        transaction_date=tx_date,
        notes=notes.strip(),
        ai_suggested=False,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx, ""


def list_income(db: Session, user_id: int, limit: int = 10) -> list[Transaction]:
    return list(
        db.scalars(
            select(Transaction)
            .where(Transaction.user_id == user_id, Transaction.transaction_type == "income")
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
            .limit(limit)
        ).all()
    )
