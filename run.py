import os
from datetime import datetime, date, timedelta
from app import create_app, db
from app.models import User, Category, Income, Expense, Budget

app = create_app()

def seed_sample_data():
    # 1. Seed Admin User
    admin_user = User.query.filter_by(username='admin').first()
    if not admin_user:
        admin_user = User(
            first_name='System',
            last_name='Administrator',
            username='admin',
            email='admin@expensetracker.com',
            mobile='1234567890',
            is_admin=True,
            email_verified=True,
            profile_pic='profiles/default.png'
        )
        admin_user.set_password('AdminPassword123!')
        db.session.add(admin_user)
        db.session.commit()
        # Seed default categories for admin too
        from app.auth.routes import seed_default_categories
        seed_default_categories(admin_user.id)
        print("Admin account seeded (admin / AdminPassword123!)")

    # 2. Seed Standard User
    test_user = User.query.filter_by(username='user').first()
    if not test_user:
        test_user = User(
            first_name='John',
            last_name='Doe',
            username='user',
            email='user@expensetracker.com',
            mobile='9876543210',
            is_admin=False,
            email_verified=True,
            profile_pic='profiles/default.png'
        )
        test_user.set_password('UserPassword123!')
        db.session.add(test_user)
        db.session.commit()
        
        # Seed default categories for test user
        from app.auth.routes import seed_default_categories
        seed_default_categories(test_user.id)
        print("Standard test account seeded (user / UserPassword123!)")
        
        # Load the user's categories for populating samples
        cats = {c.name: c for c in Category.query.filter_by(user_id=test_user.id).all()}
        
        # Seed sample Incomes
        today = date.today()
        income1 = Income(user_id=test_user.id, amount=5000.0, source='Salary', description='Monthly main salary payout', date=today - timedelta(days=5))
        income2 = Income(user_id=test_user.id, amount=650.0, source='Investment', description='Quarterly stock dividends', date=today - timedelta(days=2))
        income3 = Income(user_id=test_user.id, amount=300.0, source='Business', description='Freelance design gig payment', date=today - timedelta(days=12))
        db.session.add_all([income1, income2, income3])
        
        # Seed sample Expenses
        exp1 = Expense(user_id=test_user.id, category_id=cats['Grocery'].id, amount=120.50, description='Weekly grocery shopping at supermarket', date=today - timedelta(days=4))
        exp2 = Expense(user_id=test_user.id, category_id=cats['Fuel'].id, amount=45.00, description='Gas station refuel', date=today - timedelta(days=3))
        exp3 = Expense(user_id=test_user.id, category_id=cats['Rent'].id, amount=1200.00, description='Monthly house rental payment', date=today - timedelta(days=10))
        exp4 = Expense(user_id=test_user.id, category_id=cats['Entertainment'].id, amount=75.00, description='Movie tickets and dinner', date=today - timedelta(days=1))
        exp5 = Expense(user_id=test_user.id, category_id=cats['Electricity'].id, amount=110.00, description='Power utility bill', date=today - timedelta(days=8))
        exp6 = Expense(user_id=test_user.id, category_id=cats['Food'].id, amount=35.20, description='Lunch with colleagues', date=today)
        db.session.add_all([exp1, exp2, exp3, exp4, exp5, exp6])
        
        # Seed sample Budgets
        budget_overall = Budget(user_id=test_user.id, category_id=None, amount=3000.0, month=today.month, year=today.year)
        budget_grocery = Budget(user_id=test_user.id, category_id=cats['Grocery'].id, amount=400.0, month=today.month, year=today.year)
        budget_fuel = Budget(user_id=test_user.id, category_id=cats['Fuel'].id, amount=150.0, month=today.month, year=today.year)
        budget_entertainment = Budget(user_id=test_user.id, category_id=cats['Entertainment'].id, amount=200.0, month=today.month, year=today.year)
        db.session.add_all([budget_overall, budget_grocery, budget_fuel, budget_entertainment])
        
        db.session.commit()
        print("Sample financial data seeded for user.")

# Initialize SQLite database
with app.app_context():
    # Make sure default profile pic is present in static folder (we'll save a default icon there)
    default_pic_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'profiles')
    os.makedirs(default_pic_dir, exist_ok=True)
    default_pic_path = os.path.join(default_pic_dir, 'default.png')
    if not os.path.exists(default_pic_path):
        # Write a dummy placeholder for default profile image or empty byte file
        with open(default_pic_path, 'wb') as f:
            f.write(b"") # Empty file works, we can also write a small binary image later if needed
            
    db.create_all()
    seed_sample_data()

if __name__ == '__main__':
    # Run the application locally
    app.run(host='0.0.0.0', port=5000, debug=True)
