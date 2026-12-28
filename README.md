# Smart-spend-Ai-Expense-Tracker
## Features
- **Authentication & Isolation:** Registration, login, logout, salted `bcrypt` password hashing, and one-click **Continue as Demo User** mode. Every database query is strictly filtered by `user_id`.
- **Dashboard:** Income, Expenses, Available Balance, Monthly Savings KPIs, Monthly Income vs Expense chart, Category Donut chart, Weekly Spending chart, Budget Progress alerts, AI Insights, and Recent Transactions.
- **Income & Expense Entry:** Full validation, payment methods, notes, and optional **Gemini AI Expense Categorization** (with manual override and offline safety).
- **Transaction History:** Live search, type/category/date filters, sorting, editing, deletion, and formula-safe CSV export.
- **Monthly Budgets:** Category-wise limits with automatic **80% warning** and **exceeded budget** alerts.
- **SmartSpend AI Assistant:** Chatbot backed strictly by exact SQLAlchemy calculations before calling Gemini.
- **Savings Goals:** Target amount, saved progress, remaining amount, target date, and incremental contributions.
- **Reports & Analytics:** Daily, Weekly, Monthly, and Yearly Plotly visualizations plus CSV download.
- **Profile & Settings:** Name, email, currency (default `INR ₹`), theme (`dark`/`light`), password change, sample data loader, and logout.

## Folder Structure
```text
SmartSpend_Ai-Expence-Tracker/
├── app.py                     # Entry point: Auth + Demo login + navigation hub
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variable template
├── .gitignore
├── config/settings.py         # App settings, categories, currencies
├── database/
│   ├── db.py                  # SQLAlchemy engine, foreign keys, session helper
│   ├── models.py              # ORM tables: Users, Transactions, Budgets, SavingsGoals, AIInsights, ChatMessages
│   └── schema.sql             # SQLite DDL reference
├── ai/
│   ├── prompts.py             # Reusable Gemini system prompts
│   ├── categorizer.py         # Structured JSON expense categorizer
│   ├── analyzer.py            # Monthly AI spending insights generator
│   └── assistant.py           # Data-grounded chatbot
├── services/
│   ├── auth_service.py        # bcrypt auth & isolated demo user creator
│   ├── income_service.py      # Income CRUD
│   ├── expense_service.py     # Expense & transaction CRUD
│   ├── budget_service.py      # Monthly budgets
│   ├── goal_service.py        # Savings goals
│   └── report_service.py      # Pandas reports & safe CSV export
├── utils/
│   ├── calculations.py        # Verified SQL aggregations & Gemini context snapshot
│   ├── validators.py          # Email, password, amount, category validation
│   ├── helpers.py             # Currency formatting, CSS loader, session guard
│   └── sample_data.py         # Realistic INR demo dataset
├── assets/style.css           # Custom Streamlit styling
└── pages/
    ├── 1_Dashboard.py
    ├── 2_Add_Income.py
    ├── 3_Add_Expense.py
    ├── 4_Transactions.py
    ├── 5_Budget.py
    ├── 6_AI_Assistant.py
    ├── 7_Savings_Goals.py
    ├── 8_Reports.py
    └── 9_Profile_Settings.py
```

## Run Locally
```bash
cd SmartSpend_Python
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your GEMINI_API_KEY inside .env (never commit .env to GitHub!)
streamlit run app.py
```
