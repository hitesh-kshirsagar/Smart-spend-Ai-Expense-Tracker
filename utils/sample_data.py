"""Sample INR starter data seeder for testing and college presentations."""

import calendar
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func, select

from database.models import Budget, SavingsGoal, Transaction


def _safe_date(year: int, month: int, day: int) -> str:
    last_day = calendar.monthrange(year, month)[1]
    return f"{year:04d}-{month:02d}-{min(max(1, day), last_day):02d}"


def _shift_month(year: int, month: int, delta: int) -> tuple[int, int]:
    total = (year * 12 + (month - 1)) + delta
    return total // 12, (total % 12) + 1


def seed_sample_data_for_user(db: Session, user_id: int) -> int:
    today = date.today()
    cy, cm = today.year, today.month
    max_day = min(today.day, 28)

    m1_y, m1_m = _shift_month(cy, cm, -1)
    m2_y, m2_m = _shift_month(cy, cm, -2)

    entries = [
        # Current month income
        ("income", 62000, "Monthly Software Engineering Salary", "Salary", "Bank Transfer", _safe_date(cy, cm, 1), "Net salary credited", False),
        ("income", 14500, "Web Analytics Freelance Project", "Freelancing", "UPI", _safe_date(cy, cm, min(10, max_day)), "Dashboard milestone", False),
        ("income", 3200, "Mutual Fund Dividend", "Investments", "Bank Transfer", _safe_date(cy, cm, min(14, max_day)), "Quarterly payout", False),
        # Current month expenses
        ("expense", 14500, "2BHK Apartment Rent", "Rent", "Bank Transfer", _safe_date(cy, cm, 2), "Monthly house rent", False),
        ("expense", 4850, "D-Mart Monthly Groceries", "Groceries", "UPI", _safe_date(cy, cm, 3), "Monthly pantry", True),
        ("expense", 1240, "Electricity & Water Bill", "Bills", "Net Banking", _safe_date(cy, cm, 4), "Utilities", True),
        ("expense", 699, "Fiber Broadband Internet", "Bills", "UPI", _safe_date(cy, cm, 5), "Home internet plan", True),
        ("expense", 450, "Domino's Pizza Dinner", "Food", "UPI", _safe_date(cy, cm, min(6, max_day)), "Weekend dinner", True),
        ("expense", 950, "Petrol Refill", "Travel", "Credit Card", _safe_date(cy, cm, min(8, max_day)), "Commute fuel", True),
        ("expense", 1850, "Online AI & DSA Course", "Education", "Credit Card", _safe_date(cy, cm, min(9, max_day)), "MCA study prep", True),
        ("expense", 2890, "Running Shoes", "Shopping", "Debit Card", _safe_date(cy, cm, min(11, max_day)), "Sports shoes", True),
        ("expense", 1120, "Cafe Coffee & Lunch", "Food", "UPI", _safe_date(cy, cm, min(13, max_day)), "Weekday dining", True),
        ("expense", 780, "Pharmacy & Health Check", "Healthcare", "UPI", _safe_date(cy, cm, min(15, max_day)), "Vitamins", True),
        ("expense", 640, "Movie Tickets & Popcorn", "Entertainment", "UPI", _safe_date(cy, cm, min(17, max_day)), "Cinema", True),
        ("expense", 1650, "Swiggy Restaurant Meals", "Food", "UPI", _safe_date(cy, cm, min(19, max_day)), "Workweek meals", True),
        ("expense", 1420, "Metro Card & Cab Rides", "Travel", "UPI", _safe_date(cy, cm, min(21, max_day)), "City travel", True),
        ("expense", 1550, "Fresh Produce Top-up", "Groceries", "UPI", _safe_date(cy, cm, min(22, max_day)), "Vegetables & dairy", True),
        ("expense", 980, "Sunday Family Dinner", "Food", "Credit Card", _safe_date(cy, cm, min(24, max_day)), "Restaurant dinner", True),
        # Previous month
        ("income", 62000, "Monthly Software Engineering Salary", "Salary", "Bank Transfer", _safe_date(m1_y, m1_m, 1), "", False),
        ("income", 9000, "Landing Page Freelance Work", "Freelancing", "UPI", _safe_date(m1_y, m1_m, 12), "", False),
        ("expense", 14500, "2BHK Apartment Rent", "Rent", "Bank Transfer", _safe_date(m1_y, m1_m, 2), "", False),
        ("expense", 4300, "Supermarket Groceries", "Groceries", "UPI", _safe_date(m1_y, m1_m, 5), "", True),
        ("expense", 1890, "Electricity & Broadband", "Bills", "Net Banking", _safe_date(m1_y, m1_m, 7), "", True),
        ("expense", 3150, "Restaurants & Delivery", "Food", "UPI", _safe_date(m1_y, m1_m, 10), "", True),
        ("expense", 2100, "Petrol & Transit", "Travel", "Credit Card", _safe_date(m1_y, m1_m, 14), "", True),
        ("expense", 4200, "Winter Jacket", "Shopping", "Credit Card", _safe_date(m1_y, m1_m, 18), "", True),
        # Two months ago
        ("income", 60000, "Monthly Salary", "Salary", "Bank Transfer", _safe_date(m2_y, m2_m, 1), "", False),
        ("expense", 14500, "2BHK Apartment Rent", "Rent", "Bank Transfer", _safe_date(m2_y, m2_m, 2), "", False),
        ("expense", 4600, "Groceries", "Groceries", "UPI", _safe_date(m2_y, m2_m, 6), "", True),
        ("expense", 2900, "Dining & Snacks", "Food", "UPI", _safe_date(m2_y, m2_m, 12), "", True),
        ("expense", 2400, "Train Tickets Home", "Travel", "UPI", _safe_date(m2_y, m2_m, 20), "", True),
    ]

    for tx_type, amount, desc, cat, method, tx_date, notes, ai_flag in entries:
        db.add(
            Transaction(
                user_id=user_id,
                transaction_type=tx_type,
                amount=float(amount),
                description=desc,
                category=cat,
                payment_method=method,
                transaction_date=tx_date,
                notes=notes,
                ai_suggested=ai_flag,
            )
        )

    for cat, limit_val in [
        ("Food", 5000.0),       # 84% warning
        ("Groceries", 7000.0),  # 91% warning
        ("Shopping", 2500.0),   # 115% exceeded
        ("Travel", 3000.0),
        ("Bills", 3000.0),
    ]:
        existing = db.scalar(
            select(Budget).where(
                Budget.user_id == user_id,
                Budget.category == cat,
                Budget.month == cm,
                Budget.year == cy,
            )
        )
        if existing:
            existing.monthly_limit = limit_val
        else:
            db.add(Budget(user_id=user_id, category=cat, monthly_limit=limit_val, month=cm, year=cy))

    goal_count = db.scalar(select(func.count()).select_from(SavingsGoal).where(SavingsGoal.user_id == user_id)) or 0
    if goal_count == 0:
        g1_y, g1_m = _shift_month(cy, cm, 6)
        g2_y, g2_m = _shift_month(cy, cm, 12)
        db.add(
            SavingsGoal(
                user_id=user_id,
                goal_name="Buy a Laptop",
                target_amount=55000.0,
                saved_amount=22000.0,
                target_date=_safe_date(g1_y, g1_m, 15),
                description="Upgrading laptop for MCA project work.",
            )
        )
        db.add(
            SavingsGoal(
                user_id=user_id,
                goal_name="Emergency Fund",
                target_amount=120000.0,
                saved_amount=48000.0,
                target_date=_safe_date(g2_y, g2_m, 28),
                description="Buffer covering six months of essential bills.",
            )
        )

    db.commit()
    return len(entries)
