from datetime import datetime, timedelta
from flask import render_template, redirect, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.main import main
from app.models import Income, Expense, Budget, Category, Notification

@main.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))

@main.route('/dashboard')
@login_required
def dashboard():
    today = datetime.utcnow().date()
    current_month = today.month
    current_year = today.year
    
    # 1. Total Income, Expense, Balance
    total_income = db.session.query(func.sum(Income.amount)).filter_by(user_id=current_user.id).scalar() or 0.0
    total_expense = db.session.query(func.sum(Expense.amount)).filter_by(user_id=current_user.id).scalar() or 0.0
    current_balance = total_income - total_expense
    
    # 2. Monthly Income, Monthly Expense, Monthly Savings
    monthly_income = db.session.query(func.sum(Income.amount)).filter(
        Income.user_id == current_user.id,
        func.extract('month', Income.date) == current_month,
        func.extract('year', Income.date) == current_year
    ).scalar() or 0.0
    
    monthly_expense = db.session.query(func.sum(Expense.amount)).filter(
        Expense.user_id == current_user.id,
        func.extract('month', Expense.date) == current_month,
        func.extract('year', Expense.date) == current_year
    ).scalar() or 0.0
    
    monthly_savings = monthly_income - monthly_expense
    
    # 3. Monthly Budget & Budget Remaining
    # Look for overall budget (category_id is Null) first, otherwise sum of category budgets
    overall_budget = Budget.query.filter_by(user_id=current_user.id, category_id=None, month=current_month, year=current_year).first()
    if overall_budget:
        total_budget = overall_budget.amount
    else:
        # Sum of specific category budgets
        total_budget = db.session.query(func.sum(Budget.amount)).filter_by(user_id=current_user.id, month=current_month, year=current_year).scalar() or 0.0
        
    budget_remaining = total_budget - monthly_expense if total_budget > 0 else 0.0
    
    # 4. Recent Transactions (Merge Income & Expenses)
    incomes = Income.query.filter_by(user_id=current_user.id).all()
    expenses = Expense.query.filter_by(user_id=current_user.id).all()
    
    transactions = []
    for inc in incomes:
        transactions.append({
            'id': inc.id,
            'type': 'income',
            'amount': inc.amount,
            'source_or_category': inc.source,
            'description': inc.description or '',
            'date': inc.date,
            'color': '#10ac84'
        })
    for exp in expenses:
        transactions.append({
            'id': exp.id,
            'type': 'expense',
            'amount': exp.amount,
            'source_or_category': exp.category.name if exp.category else 'Expense',
            'description': exp.description or '',
            'date': exp.date,
            'color': exp.category.color if exp.category else '#ff6b6b',
            'receipt_image': exp.receipt_image
        })
        
    # Sort transactions by date desc, then by id desc
    transactions.sort(key=lambda t: t['date'], reverse=True)
    recent_transactions = transactions[:10]
    total_transactions_count = len(transactions)

    # 5. Chart Data: Expense by Category (Current Month)
    cat_expenses = db.session.query(
        Category.name,
        Category.color,
        func.sum(Expense.amount)
    ).join(Expense, Expense.category_id == Category.id).filter(
        Expense.user_id == current_user.id,
        func.extract('month', Expense.date) == current_month,
        func.extract('year', Expense.date) == current_year
    ).group_by(Category.id).all()
    
    cat_expense_labels = [item[0] for item in cat_expenses]
    cat_expense_colors = [item[1] for item in cat_expenses]
    cat_expense_data = [item[2] for item in cat_expenses]

    # 6. Chart Data: Monthly Expense Trend (Last 6 Months)
    trend_labels = []
    trend_data = []
    
    # Determine the last 6 months
    for i in range(5, -1, -1):
        target_date = today - timedelta(days=i*30)
        t_month = target_date.month
        t_year = target_date.year
        
        month_sum = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            func.extract('month', Expense.date) == t_month,
            func.extract('year', Expense.date) == t_year
        ).scalar() or 0.0
        
        trend_labels.append(target_date.strftime('%B %Y'))
        trend_data.append(month_sum)

    # 7. Chart Data: Budget Usage (Category Budgets vs Expenses for Current Month)
    category_budgets = Budget.query.filter(
        Budget.user_id == current_user.id,
        Budget.category_id != None,
        Budget.month == current_month,
        Budget.year == current_year
    ).all()
    
    budget_usage_labels = []
    budget_usage_budgeted = []
    budget_usage_spent = []
    
    for b in category_budgets:
        actual_spent = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.category_id == b.category_id,
            func.extract('month', Expense.date) == current_month,
            func.extract('year', Expense.date) == current_year
        ).scalar() or 0.0
        
        budget_usage_labels.append(b.category.name)
        budget_usage_budgeted.append(b.amount)
        budget_usage_spent.append(actual_spent)
        
        # Check for alert status and generate notification if spent > budget and notification doesn't exist
        if actual_spent > b.amount:
            msg = f"Alert: You have exceeded your budget for category '{b.category.name}'! Budgeted: {b.amount}, Spent: {actual_spent}"
            # Check if notification exists already for this month
            notif_exists = Notification.query.filter(
                Notification.user_id == current_user.id,
                Notification.message.like(f"%'{b.category.name}'%"),
                func.extract('month', Notification.created_at) == current_month,
                func.extract('year', Notification.created_at) == current_year
            ).first()
            if not notif_exists:
                new_notif = Notification(user_id=current_user.id, message=msg)
                db.session.add(new_notif)
                db.session.commit()

    # Get notifications
    notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).order_by(Notification.created_at.desc()).limit(5).all()

    return render_template(
        'main/dashboard.html',
        title='Dashboard',
        total_income=total_income,
        total_expense=total_expense,
        current_balance=current_balance,
        monthly_income=monthly_income,
        monthly_expense=monthly_expense,
        monthly_savings=monthly_savings,
        total_budget=total_budget,
        budget_remaining=budget_remaining,
        recent_transactions=recent_transactions,
        total_transactions=total_transactions_count,
        cat_expense_labels=cat_expense_labels,
        cat_expense_colors=cat_expense_colors,
        cat_expense_data=cat_expense_data,
        trend_labels=trend_labels,
        trend_data=trend_data,
        budget_usage_labels=budget_usage_labels,
        budget_usage_budgeted=budget_usage_budgeted,
        budget_usage_spent=budget_usage_spent,
        notifications=notifications
    )
