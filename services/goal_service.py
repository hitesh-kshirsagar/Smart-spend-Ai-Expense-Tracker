"""Savings goals CRUD service."""

from sqlalchemy import select
from sqlalchemy.orm import Session
from database.models import SavingsGoal
from utils.validators import validate_amount


def list_goals(db: Session, user_id: int) -> list[SavingsGoal]:
    return list(
        db.scalars(
            select(SavingsGoal)
            .where(SavingsGoal.user_id == user_id)
            .order_by(SavingsGoal.target_date.asc(), SavingsGoal.id.desc())
        ).all()
    )


def create_goal(
    db: Session,
    user_id: int,
    goal_name: str,
    target_amount: float,
    saved_amount: float,
    target_date: str,
    description: str = "",
) -> tuple[SavingsGoal | None, str]:
    if len(goal_name.strip()) < 2:
        return None, "Goal name is required."
    ok, err = validate_amount(target_amount)
    if not ok:
        return None, err
    if saved_amount < 0:
        return None, "Saved amount cannot be negative."

    goal = SavingsGoal(
        user_id=user_id,
        goal_name=goal_name.strip(),
        target_amount=round(float(target_amount), 2),
        saved_amount=round(float(saved_amount), 2),
        target_date=target_date,
        description=description.strip(),
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal, ""


def add_contribution(db: Session, user_id: int, goal_id: int, amount: float) -> tuple[bool, str]:
    goal = db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id))
    if not goal:
        return False, "Savings goal not found."
    ok, err = validate_amount(amount)
    if not ok:
        return False, err
    goal.saved_amount = round(float(goal.saved_amount) + float(amount), 2)
    db.commit()
    return True, ""


def delete_goal(db: Session, user_id: int, goal_id: int) -> bool:
    goal = db.scalar(select(SavingsGoal).where(SavingsGoal.id == goal_id, SavingsGoal.user_id == user_id))
    if not goal:
        return False
    db.delete(goal)
    db.commit()
    return True
