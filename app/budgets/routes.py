from datetime import datetime
from flask import render_template, redirect, url_for, flash, request
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.budgets import budgets
from app.models import Budget, Category, Expense
from app.budgets.forms import BudgetForm

@budgets.route('/')
@login_required
def list_budgets():
    # Filter by month and year, default to current month/year
    today = datetime.utcnow()
    month = request.args.get('month', today.month, type=int)
    year = request.args.get('year', today.year, type=int)
    
    # Get all categories for dropdown
    categories = Category.query.filter_by(user_id=current_user.id, type='expense').all()
    
    # Query budgets for user in selected month/year
    budget_records = Budget.query.filter_by(user_id=current_user.id, month=month, year=year).all()
    
    budget_details = []
    for b in budget_records:
        if b.category_id is None:
            # Overall monthly budget
            label = "Overall Monthly Budget"
            color = "#3b82f6"
            # Sum of all expenses in that month
            spent = db.session.query(func.sum(Expense.amount)).filter(
                Expense.user_id == current_user.id,
                func.extract('month', Expense.date) == month,
                func.extract('year', Expense.date) == year
            ).scalar() or 0.0
        else:
            # Category budget
            label = f"{b.category.name} Budget"
            color = b.category.color
            spent = db.session.query(func.sum(Expense.amount)).filter(
                Expense.user_id == current_user.id,
                Expense.category_id == b.category_id,
                func.extract('month', Expense.date) == month,
                func.extract('year', Expense.date) == year
            ).scalar() or 0.0
            
        remaining = b.amount - spent
        percent = min(100, int((spent / b.amount) * 100)) if b.amount > 0 else 0
        
        status = "On Track"
        if percent >= 100:
            status = "Exceeded"
        elif percent >= 80:
            status = "Warning"
            
        budget_details.append({
            'id': b.id,
            'label': label,
            'color': color,
            'amount': b.amount,
            'spent': spent,
            'remaining': remaining,
            'percent': percent,
            'status': status
        })
        
    return render_template(
        'budgets/manage.html',
        title='Budget Management',
        budgets=budget_details,
        selected_month=month,
        selected_year=year,
        months=[(1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'), (5, 'May'), (6, 'June'),
                (7, 'July'), (8, 'August'), (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')],
        years=range(today.year - 1, today.year + 5)
    )

@budgets.route('/add', methods=['GET', 'POST'])
@login_required
def add_budget():
    form = BudgetForm()
    # Populate Category choices: 0 for Overall, and category IDs
    categories = Category.query.filter_by(user_id=current_user.id, type='expense').all()
    form.category_id.choices = [(0, 'Overall Monthly Budget')] + [(c.id, c.name) for c in categories]
    
    # Set default values for month/year if GET
    if request.method == 'GET':
        today = datetime.utcnow()
        form.month.data = today.month
        form.year.data = today.year
        
    if form.validate_on_submit():
        category_id = form.category_id.data
        db_cat_id = None if category_id == 0 else category_id
        
        # Check if budget already exists for this category, month, and year
        existing = Budget.query.filter_by(
            user_id=current_user.id,
            category_id=db_cat_id,
            month=form.month.data,
            year=form.year.data
        ).first()
        
        if existing:
            flash('A budget for this category and month/year already exists. You can edit the existing one.', 'warning')
            return redirect(url_for('budgets.list_budgets', month=form.month.data, year=form.year.data))
            
        budget = Budget(
            user_id=current_user.id,
            category_id=db_cat_id,
            amount=form.amount.data,
            month=form.month.data,
            year=form.year.data
        )
        db.session.add(budget)
        db.session.commit()
        flash('Budget created successfully!', 'success')
        return redirect(url_for('budgets.list_budgets', month=form.month.data, year=form.year.data))
        
    return render_template('budgets/budget_form.html', title='Add Budget', form=form, legend='Set New Budget')

@budgets.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_budget(id):
    budget = Budget.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    form = BudgetForm()
    
    categories = Category.query.filter_by(user_id=current_user.id, type='expense').all()
    form.category_id.choices = [(0, 'Overall Monthly Budget')] + [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        category_id = form.category_id.data
        db_cat_id = None if category_id == 0 else category_id
        
        # Check if updated category/month/year duplicates another budget
        existing = Budget.query.filter(
            Budget.user_id == current_user.id,
            Budget.category_id == db_cat_id,
            Budget.month == form.month.data,
            Budget.year == form.year.data,
            Budget.id != id
        ).first()
        
        if existing:
            flash('Another budget for this target, month, and year already exists.', 'warning')
            return redirect(url_for('budgets.list_budgets', month=form.month.data, year=form.year.data))
            
        budget.category_id = db_cat_id
        budget.amount = form.amount.data
        budget.month = form.month.data
        budget.year = form.year.data
        db.session.commit()
        
        flash('Budget updated successfully!', 'success')
        return redirect(url_for('budgets.list_budgets', month=form.month.data, year=form.year.data))
        
    elif request.method == 'GET':
        form.category_id.data = 0 if budget.category_id is None else budget.category_id
        form.amount.data = budget.amount
        form.month.data = budget.month
        form.year.data = budget.year
        
    return render_template('budgets/budget_form.html', title='Edit Budget', form=form, legend='Edit Budget')

@budgets.route('/delete/<int:id>', methods=['POST'])
@login_required
def delete_budget(id):
    budget = Budget.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    month = budget.month
    year = budget.year
    db.session.delete(budget)
    db.session.commit()
    flash('Budget has been deleted.', 'success')
    return redirect(url_for('budgets.list_budgets', month=month, year=year))
