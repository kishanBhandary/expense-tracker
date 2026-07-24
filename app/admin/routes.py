import os
from functools import wraps
from flask import render_template, redirect, url_for, flash, request, abort, current_app
from flask_login import current_user, login_required
from sqlalchemy import func

from app import db
from app.admin import admin
from app.models import User, LoginHistory, Income, Expense, Category, Budget

# Custom Admin authorization decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            abort(403)  # Forbidden access
        return f(*args, **kwargs)
    return decorated_function

@admin.route('/')
@admin.route('/dashboard')
@login_required
@admin_required
def dashboard():
    # System statistics
    total_users = User.query.count()
    total_income = db.session.query(func.sum(Income.amount)).scalar() or 0.0
    total_expense = db.session.query(func.sum(Expense.amount)).scalar() or 0.0
    total_budgets = Budget.query.count()
    
    # User lists
    users = User.query.order_by(User.created_at.desc()).all()
    
    # Recent system login attempts
    logins = LoginHistory.query.order_by(LoginHistory.login_time.desc()).limit(15).all()
    
    return render_template(
        'admin/dashboard.html',
        title='Admin Panel',
        total_users=total_users,
        total_income=total_income,
        total_expense=total_expense,
        total_budgets=total_budgets,
        users=users,
        logins=logins
    )

@admin.route('/users/toggle-active/<int:id>', methods=['POST'])
@login_required
@admin_required
def toggle_user_active(id):
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own admin account.', 'danger')
        return redirect(url_for('admin.dashboard'))
        
    user.is_active = not user.is_active
    db.session.commit()
    status = "activated" if user.is_active else "deactivated"
    flash(f"User account for '{user.username}' has been successfully {status}.", 'success')
    return redirect(url_for('admin.dashboard'))

@admin.route('/users/toggle-admin/<int:id>', methods=['POST'])
@login_required
@admin_required
def toggle_user_admin(id):
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('You cannot demote yourself from admin status.', 'danger')
        return redirect(url_for('admin.dashboard'))
        
    user.is_admin = not user.is_admin
    db.session.commit()
    status = "promoted to Admin" if user.is_admin else "demoted to regular User"
    flash(f"User '{user.username}' has been {status}.", 'success')
    return redirect(url_for('admin.dashboard'))

@admin.route('/users/delete/<int:id>', methods=['POST'])
@login_required
@admin_required
def delete_user(id):
    user = User.query.get_or_404(id)
    if user.id == current_user.id:
        flash('You cannot delete your own admin account.', 'danger')
        return redirect(url_for('admin.dashboard'))
        
    # Delete uploaded profile picture if not default
    if user.profile_pic != 'profiles/default.png':
        old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], user.profile_pic)
        if os.path.exists(old_path):
            try:
                os.remove(old_path)
            except Exception as e:
                current_app.logger.error(f"Error removing profile photo: {e}")
                
    # Delete receipt photos for user's expenses
    for exp in user.expenses:
        if exp.receipt_image:
            path = os.path.join(current_app.config['UPLOAD_FOLDER'], exp.receipt_image)
            if os.path.exists(path):
                try:
                    os.remove(path)
                except Exception as e:
                    current_app.logger.error(f"Error removing receipt photo: {e}")
                    
    db.session.delete(user)
    db.session.commit()
    flash(f"User account for '{user.username}' has been permanently deleted.", 'success')
    return redirect(url_for('admin.dashboard'))

@admin.route('/login-history')
@login_required
@admin_required
def login_history():
    history_records = LoginHistory.query.order_by(LoginHistory.login_time.desc()).all()
    return render_template('admin/login_history.html', title='System Login History', history=history_records)
