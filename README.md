# 💰 Expense Tracker & Budget Management System

A modern, premium, and feature-rich personal finance web application built using **Python**, **Flask**, **SQLite** (via SQLAlchemy ORM), **Bootstrap 5**, and **Chart.js**.

This application is designed to help users log income streams, track category-specific expenses, configure monthly budgets, analyze financial health with interactive visualizations, and export comprehensive statements (PDF, Excel, CSV) or print directly.

---

## ✨ Features

### 👤 User Authentication & Security
*   Secure sign-up, sign-in, and profile management.
*   Werkzeug password hashing and secure Flask sessions.
*   Full CSRF protection across all forms using Flask-WTF.
*   Profile picture uploads with custom filename sanitization.
*   **Security Auditing**: Access logging for successful/failed logins (tracking IP, timestamp, user agent).

### 📊 Interactive Financial Dashboard
*   **KPI Widgets**: Real-time display of Total Income, Total Expenses, Current Balance, and Budget Remaining.
*   **Visual Charts (Chart.js)**:
    *   *Monthly Expense Trend*: Smooth line chart showcasing spending patterns over time.
    *   *Income vs. Expense*: Doughnut chart representing current-month cashflow ratios.
    *   *Category Distribution*: Color-coded doughnut breakdown of spending by category.
    *   *Budget vs. Actual*: Comparative bar chart matching category limits against actual expenses.

### 💸 Income & Expense Management
*   Add, edit, search, and delete transactions.
*   Category-specific expense categorization (Rent, Food, Grocery, Fuel, Entertainment, Utilities, etc.) with custom colored labels.
*   Supports uploading transaction receipt images for auditability.
*   Search filter by text search (source/description) and date ranges.

### 🎯 Budget Management
*   Configure monthly limits for specific spending categories or an overall monthly threshold.
*   Real-time progress bars with warning statuses:
    *   🟢 **On Track** (Spent < 80% of limit)
    *   🟡 **Warning** (Spent between 80% and 100% of limit)
    *   🔴 **Over Spent** (Spent exceeded 100% of limit)
*   Integrated system alert notifications on the dashboard upon budget threshold violations.

### 📄 Financial Statements & Reporting
*   Filter transactions by **Daily, Weekly, Monthly, Yearly**, or a **Custom Date Range**.
*   **PDF Export**: Formatted tables using ReportLab, clean fonts, and structural layout.
*   **Excel Export**: Multi-sheet workbook (`Summary`, `Incomes`, `Expenses`) with openpyxl auto-formatting.
*   **CSV Export**: Quick raw transactional dump for external analysis.
*   **Printable Statements**: Styled template optimized for paper printing (hiding navbars/sidebars/background gradients).

### 🛠️ Administrative Portal
*   Reserved for accounts marked `is_admin=True`.
*   System-wide statistics: total active users, global registered incomes, global expenses, and budgets.
*   **User Directory**: List of accounts with quick toggle buttons for activation status and admin role promotions.
*   **Audit Ledger**: Chronological listing of system logins to audit potential unauthorized access attempts.

---

## 📂 Project Structure

```text
expense-tracker/
│
├── app/
│   ├── __init__.py           # Flask App Factory initialization
│   ├── models.py             # SQLAlchemy models (User, Category, Income, Expense, Budget, etc.)
│   │
│   ├── auth/                 # Authentication Blueprint (forms, routes)
│   ├── main/                 # Main Dashboard Blueprint (routes)
│   ├── transactions/         # Transactions Blueprint (income/expense routing, forms)
│   ├── budgets/              # Budgeting Blueprint (forms, routes)
│   ├── admin/                # Admin Panel Blueprint (routes)
│   ├── reports/              # Statement generation (Excel, CSV, PDF, Print routes)
│   │
│   ├── static/               # Assets (CSS/JS files, profile/receipt uploads)
│   │   ├── css/style.css
│   │   ├── js/main.js
│   │   └── uploads/          # Profile pictures and receipts
│   │
│   └── templates/            # Jinja2 HTML Templates
│       ├── base.html
│       ├── auth/
│       ├── main/
│       ├── transactions/
│       ├── budgets/
│       ├── admin/
│       └── reports/
│
├── config.py                 # Application configuration values (SQLAlchemy, Uploads, secret keys)
├── run.py                    # App entrypoint (initializes DB, seeds test data, and runs local server)
├── requirements.txt          # Python dependencies list
└── .gitignore                # File exclusion patterns for Git
```

---

## 🚀 Installation & Local Setup

Follow these steps to set up the environment and run the application locally:

### 1. Prerequisites
Ensure you have **Python 3.12+** installed on your system.

### 2. Clone the Repository
```bash
git clone https://github.com/kishanBhandary/expense-tracker.git
cd expense-tracker
```

### 3. Create a Virtual Environment
Initialize a virtual environment to isolate the project dependencies:
```bash
python3 -m venv .venv
```

Activate the virtual environment:
*   **Linux/macOS**:
    ```bash
    source .venv/bin/activate
    ```
*   **Windows (CMD)**:
    ```cmd
    .venv\Scripts\activate.bat
    ```
*   **Windows (PowerShell)**:
    ```powershell
    .venv\Scripts\Activate.ps1
    ```

### 4. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Start the Application
Run the entry point file. This will automatically:
1. Initialize the SQLite database (`instance/expense_tracker.db`).
2. Generate all database tables.
3. Seed default system categories, user accounts, and test data.
4. Launch the local web server.

```bash
python run.py
```

The application will start running on **`http://localhost:5000`**. Open this address in your web browser.

---

## 🔑 Pre-Seeded Test Credentials

When the database is created, the system seeds two accounts for testing purposes:

### 1. Standard Test User
*   **Username**: `user`
*   **Password**: `UserPassword123!`
*   **Role**: Standard User
*   *Includes pre-loaded sample financial transactions (salary, groceries, rent, and active budgets).*

### 2. Admin User
*   **Username**: `admin`
*   **Password**: `AdminPassword123!`
*   **Role**: System Administrator
*   *Provides full access to the Admin Dashboard, User directory, and Security Audit logs.*

---

## 🛠️ Configuration Details

Configuration options can be edited directly in [config.py](file:///home/kishan/Documents/expensetracker/config.py):
*   `SECRET_KEY`: Used by Flask sessions and CSRF protection. Keep this private in production.
*   `SQLALCHEMY_DATABASE_URI`: Points to `instance/expense_tracker.db`. Easily mutable to MySQL/PostgreSQL in the future.
*   `MAX_CONTENT_LENGTH`: Restricts file uploads to `5MB` to prevent memory/storage exhaustion.
*   `UPLOAD_FOLDER`: Base directory where profile pictures (`uploads/profiles`) and transaction receipts (`uploads/receipts`) are saved.
