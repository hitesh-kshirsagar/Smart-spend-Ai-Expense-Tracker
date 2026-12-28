"""Central configuration constants for SmartSpend (Python / Streamlit)."""

import os
from dotenv import load_dotenv

load_dotenv()

APP_NAME = "SmartSpend"
APP_TAGLINE = "AI-Powered Personal Expense Tracker"

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./smartspend.db")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-helium").strip() or "gemini-helium"

EXPENSE_CATEGORIES = [
    "Food",
    "Shopping",
    "Travel",
    "Education",
    "Healthcare",
    "Entertainment",
    "Bills",
    "Rent",
    "Groceries",
    "Other",
]

INCOME_SOURCES = [
    "Salary",
    "Business",
    "Freelancing",
    "Investments",
    "Other",
]

PAYMENT_METHODS = [
    "UPI",
    "Bank Transfer",
    "Credit Card",
    "Debit Card",
    "Cash",
    "Net Banking",
]

CURRENCIES = {
    "INR": {"symbol": "₹", "label": "Indian Rupee (₹)"},
    "USD": {"symbol": "$", "label": "US Dollar ($)"},
    "EUR": {"symbol": "€", "label": "Euro (€)"},
    "GBP": {"symbol": "£", "label": "British Pound (£)"},
}

DEFAULT_CURRENCY = "INR"
DEFAULT_THEME = "dark"

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

CATEGORY_COLORS = {
    "Food": "#10B981",
    "Shopping": "#3B82F6",
    "Travel": "#F59E0B",
    "Education": "#6366F1",
    "Healthcare": "#EF4444",
    "Entertainment": "#06B6D4",
    "Bills": "#64748B",
    "Rent": "#1E293B",
    "Groceries": "#22C55E",
    "Other": "#94A3B8",
}
