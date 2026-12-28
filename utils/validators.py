"""Input validation helpers for SmartSpend."""

import re
from config.settings import EXPENSE_CATEGORIES, INCOME_SOURCES, PAYMENT_METHODS

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip()))


def validate_password(password: str) -> tuple[bool, str]:
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    return True, ""


def validate_amount(amount: float) -> tuple[bool, str]:
    if amount is None or amount <= 0:
        return False, "Amount must be greater than zero."
    return True, ""


def validate_category(tx_type: str, category: str) -> bool:
    if tx_type == "income":
        return category in INCOME_SOURCES
    return category in EXPENSE_CATEGORIES


def validate_payment_method(method: str) -> bool:
    return method in PAYMENT_METHODS
