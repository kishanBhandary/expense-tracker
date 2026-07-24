import os
import uuid
from datetime import datetime, date
from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import current_user, login_required
from werkzeug.utils import secure_filename
from sqlalchemy import or_, and_

from app import db
from app.transactions import transactions
from app.models import Income, Expense, Category
from app.transactions.forms import IncomeForm, ExpenseForm, CategoryForm

# ==========================================
# INCOME MANAGEMENT
# ==========================================

@transactions.route('/income', methods=['GET'])
@login_required
def list_income():
    search_query = request.args.get('search', '')
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    
    query = Income.query.filter_by(user_id=current_user.id)
    
    if search_query:
        query = query.filter(
            or_(
                Income.source.like(f"%{search_query}%"),
                Income.description.like(f"%{search_query}%"),
                Income.amount.like(f"%{search_query}%")
            )
        )
        
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            query = query.filter(Income.date >= start_date)
        except ValueError:
            pass
            
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            query = query.filter(Income.date <= end_date)
        except ValueError:
            pass
            
    incomes = query.order_by(Income.date.desc()).all()
    total_income = sum(inc.amount for inc in incomes)
    
    return render_template(
        'transactions/income.html',
        title='Income History',
        incomes=incomes,
        total_income=total_income,
        search_query=search_query,
        start_date=start_date_str,
        end_date=end_date_str
    )

@transactions.route('/income/add', methods=['GET', 'POST'])
@login_required
def add_income():
    form = IncomeForm()
    if form.validate_on_submit():
        income = Income(
            user_id=current_user.id,
            amount=form.amount.data,
            source=form.source.data,
            description=form.description.data,
            date=form.date.data
        )
        db.session.add(income)
        db.session.commit()
        flash('Income record added successfully!', 'success')
        return redirect(url_for('transactions.list_income'))
    return render_template('transactions/income_form.html', title='Add Income', form=form, legend='Add New Income')

@transactions.route('/income/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_income(id):
    income = Income.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    form = IncomeForm()
    if form.validate_on_submit():
        income.amount = form.amount.data
        income.source = form.source.data
        income.description = form.description.data
        income.date = form.date.data
        db.session.commit()
        flash('Income record updated successfully!', 'success')
        return redirect(url_for('transactions.list_income'))
    elif request.method == 'GET':
        form.amount.data = income.amount
        form.source.data = income.source
        form.description.data = income.description
        form.date.data = income.date
    return render_template('transactions/income_form.html', title='Edit Income', form=form, legend='Edit Income Record')

@transactions.route('/income/delete/<int:id>', methods=['POST'])
@login_required
def delete_income(id):
    income = Income.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    db.session.delete(income)
    db.session.commit()
    flash('Income record has been deleted.', 'success')
    return redirect(url_for('transactions.list_income'))


# ==========================================
# EXPENSE MANAGEMENT
# ==========================================

@transactions.route('/expense', methods=['GET'])
@login_required
def list_expense():
    search_query = request.args.get('search', '')
    category_id = request.args.get('category_id', '')
    start_date_str = request.args.get('start_date', '')
    end_date_str = request.args.get('end_date', '')
    
    query = Expense.query.filter_by(user_id=current_user.id)
    
    if search_query:
        query = query.filter(
            or_(
                Expense.description.like(f"%{search_query}%"),
                Expense.amount.like(f"%{search_query}%")
            )
        )
        
    if category_id:
        try:
            query = query.filter(Expense.category_id == int(category_id))
        except ValueError:
            pass
            
    if start_date_str:
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            query = query.filter(Expense.date >= start_date)
        except ValueError:
            pass
            
    if end_date_str:
        try:
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
            query = query.filter(Expense.date <= end_date)
        except ValueError:
            pass
            
    expenses = query.order_by(Expense.date.desc()).all()
    total_expense = sum(exp.amount for exp in expenses)
    
    # Load categories for the filter dropdown
    categories = Category.query.filter_by(user_id=current_user.id, type='expense').all()
    
    return render_template(
        'transactions/expense.html',
        title='Expense History',
        expenses=expenses,
        total_expense=total_expense,
        categories=categories,
        selected_category=category_id,
        search_query=search_query,
        start_date=start_date_str,
        end_date=end_date_str
    )

@transactions.route('/expense/add', methods=['GET', 'POST'])
@login_required
def add_expense():
    form = ExpenseForm()
    # Populate categories dropdown dynamically
    categories = Category.query.filter_by(user_id=current_user.id, type='expense').all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        expense = Expense(
            user_id=current_user.id,
            category_id=form.category_id.data,
            amount=form.amount.data,
            description=form.description.data,
            date=form.date.data
        )
        
        # Handle receipt file upload
        if form.receipt_image.data and not isinstance(form.receipt_image.data, str) and form.receipt_image.data.filename:
            file = form.receipt_image.data
            ext = file.filename.split('.')[-1].lower()
            filename = f"receipt_{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], 'receipts', filename)
            file.save(filepath)
            expense.receipt_image = f"receipts/{filename}"
            
        db.session.add(expense)
        db.session.commit()
        flash('Expense record added successfully!', 'success')
        return redirect(url_for('transactions.list_expense'))
        
    return render_template('transactions/expense_form.html', title='Add Expense', form=form, legend='Add New Expense')

@transactions.route('/expense/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_expense(id):
    expense = Expense.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    form = ExpenseForm()
    
    # Populate categories dropdown dynamically
    categories = Category.query.filter_by(user_id=current_user.id, type='expense').all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    
    if form.validate_on_submit():
        expense.amount = form.amount.data
        expense.category_id = form.category_id.data
        expense.description = form.description.data
        expense.date = form.date.data
        
        # Handle receipt file update
        if form.receipt_image.data and not isinstance(form.receipt_image.data, str) and form.receipt_image.data.filename:
            # Delete old receipt file if it exists
            if expense.receipt_image:
                old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], expense.receipt_image)
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except Exception as e:
                        current_app.logger.error(f"Error removing old receipt: {e}")
                        
            file = form.receipt_image.data
            ext = file.filename.split('.')[-1].lower()
            filename = f"receipt_{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], 'receipts', filename)
            file.save(filepath)
            expense.receipt_image = f"receipts/{filename}"
            
        db.session.commit()
        flash('Expense record updated successfully!', 'success')
        return redirect(url_for('transactions.list_expense'))
        
    elif request.method == 'GET':
        form.amount.data = expense.amount
        form.category_id.data = expense.category_id
        form.description.data = expense.description
        form.date.data = expense.date
        
    return render_template('transactions/expense_form.html', title='Edit Expense', form=form, legend='Edit Expense Record', expense=expense)

@transactions.route('/expense/delete/<int:id>', methods=['POST'])
@login_required
def delete_expense(id):
    expense = Expense.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    
    # Delete receipt file
    if expense.receipt_image:
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], expense.receipt_image)
        if os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception as e:
                current_app.logger.error(f"Error deleting receipt: {e}")
                
    db.session.delete(expense)
    db.session.commit()
    flash('Expense record has been deleted.', 'success')
    return redirect(url_for('transactions.list_expense'))


# ==========================================
# CATEGORIES MANAGEMENT
# ==========================================

@transactions.route('/categories', methods=['GET', 'POST'])
@login_required
def list_categories():
    form = CategoryForm()
    if form.validate_on_submit():
        category = Category(
            user_id=current_user.id,
            name=form.name.data,
            type=form.type.data,
            color=form.color.data
        )
        db.session.add(category)
        db.session.commit()
        flash(f"Category '{category.name}' created successfully!", 'success')
        return redirect(url_for('transactions.list_categories'))
        
    categories = Category.query.filter_by(user_id=current_user.id).order_by(Category.type.desc(), Category.name.asc()).all()
    return render_template('transactions/categories.html', title='Manage Categories', form=form, categories=categories)

@transactions.route('/categories/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_category(id):
    category = Category.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    form = CategoryForm()
    if form.validate_on_submit():
        category.name = form.name.data
        category.type = form.type.data
        category.color = form.color.data
        db.session.commit()
        flash('Category details updated successfully!', 'success')
        return redirect(url_for('transactions.list_categories'))
    elif request.method == 'GET':
        form.name.data = category.name
        form.type.data = category.type
        form.color.data = category.color
    return render_template('transactions/category_form.html', title='Edit Category', form=form, legend='Edit Category')

@transactions.route('/categories/delete/<int:id>', methods=['POST'])
@login_required
def delete_category(id):
    category = Category.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    # Check if there are expenses associated with this category
    expenses_count = Expense.query.filter_by(category_id=id).count()
    budgets_count = Budget.query.filter_by(category_id=id).count()
    
    if expenses_count > 0 or budgets_count > 0:
        flash(f"Cannot delete category '{category.name}' because it contains {expenses_count} expense record(s) and {budgets_count} budget(s). Delete those items first.", 'danger')
    else:
        db.session.delete(category)
        db.session.commit()
        flash('Category deleted successfully.', 'success')
        
    return redirect(url_for('transactions.list_categories'))
