"""Expense & transaction CRUD service strictly scoped to the logged-in user."""

from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from database.models import Transaction
from utils.validators import validate_amount, validate_category, validate_payment_method


def add_expense(
    db: Session,
    user_id: int,
    amount: float,
    description: str,
    category: str,
    tx_date: str,
    payment_method: str,
    notes: str = "",
    ai_suggested: bool = False,
) -> tuple[Transaction | None, str]:
    ok, err = validate_amount(amount)
    if not ok:
        return None, err
    if not validate_category("expense", category):
        return None, "Invalid expense category."
    if not validate_payment_method(payment_method):
        return None, "Invalid payment method."
    if len(description.strip()) < 2:
        return None, "Please enter an expense description."

    tx = Transaction(
        user_id=user_id,
        transaction_type="expense",
        amount=round(float(amount), 2),
        description=description.strip(),
        category=category,
        payment_method=payment_method,
        transaction_date=tx_date,
        notes=notes.strip(),
        ai_suggested=ai_suggested,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx, ""


def list_transactions(
    db: Session,
    user_id: int,
    search: str = "",
    tx_type: str = "all",
    category: str = "All",
    start_date: str = "",
    end_date: str = "",
    sort_by: str = "date_desc",
) -> list[Transaction]:
    stmt = select(Transaction).where(Transaction.user_id == user_id)

    if tx_type in ("income", "expense"):
        stmt = stmt.where(Transaction.transaction_type == tx_type)
    if category and category != "All":
        stmt = stmt.where(Transaction.category == category)
    if start_date:
        stmt = stmt.where(Transaction.transaction_date >= start_date)
    if end_date:
        stmt = stmt.where(Transaction.transaction_date <= end_date)
    if search.strip():
        like_term = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Transaction.description.ilike(like_term),
                Transaction.category.ilike(like_term),
                Transaction.notes.ilike(like_term),
                Transaction.payment_method.ilike(like_term),
            )
        )

    if sort_by == "date_asc":
        stmt = stmt.order_by(Transaction.transaction_date.asc(), Transaction.id.asc())
    elif sort_by == "amount_desc":
        stmt = stmt.order_by(Transaction.amount.desc(), Transaction.transaction_date.desc())
    elif sort_by == "amount_asc":
        stmt = stmt.order_by(Transaction.amount.asc(), Transaction.transaction_date.desc())
    else:
        stmt = stmt.order_by(Transaction.transaction_date.desc(), Transaction.id.desc())

    return list(db.scalars(stmt).all())


def update_transaction(
    db: Session,
    user_id: int,
    tx_id: int,
    tx_type: str,
    amount: float,
    description: str,
    category: str,
    payment_method: str,
    tx_date: str,
    notes: str = "",
) -> tuple[bool, str]:
    tx = db.scalar(select(Transaction).where(Transaction.id == tx_id, Transaction.user_id == user_id))
    if not tx:
        return False, "Transaction not found."
    ok, err = validate_amount(amount)
    if not ok:
        return False, err
    if not validate_category(tx_type, category):
        return False, "Invalid category for selected type."
    if not validate_payment_method(payment_method):
        return False, "Invalid payment method."

    tx.transaction_type = tx_type
    tx.amount = round(float(amount), 2)
    tx.description = description.strip()
    tx.category = category
    tx.payment_method = payment_method
    tx.transaction_date = tx_date
    tx.notes = notes.strip()
    db.commit()
    return True, ""


def delete_transaction(db: Session, user_id: int, tx_id: int) -> bool:
    tx = db.scalar(select(Transaction).where(Transaction.id == tx_id, Transaction.user_id == user_id))
    if not tx:
        return False
    db.delete(tx)
    db.commit()
    return True
