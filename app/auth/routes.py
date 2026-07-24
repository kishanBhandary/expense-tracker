import os
import uuid
from datetime import datetime, timedelta
from flask import render_template, redirect, url_for, flash, request, current_app, session
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.utils import secure_filename
from itsdangerous import URLSafeTimedSerializer

from app import db, mail
from app.auth import auth
from app.models import User, LoginHistory, Category, PasswordResetToken
from app.auth.forms import (
    RegistrationForm, LoginForm, RequestResetForm,
    ResetPasswordForm, UpdateProfileForm, ChangePasswordForm
)

# Helper function to send email & log copy to instance/emails
def send_email_helper(subject, recipient, html_body):
    from flask_mail import Message
    import threading
    
    # Write to local file for debug convenience (since standard SMTP is not set up out-of-the-box)
    try:
        log_dir = os.path.join(current_app.config['BASE_DIR'], 'instance', 'emails')
        os.makedirs(log_dir, exist_ok=True)
        filename = f"{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}_{recipient}_{subject.replace(' ', '_')}.html"
        with open(os.path.join(log_dir, filename), 'w') as f:
            f.write(html_body)
    except Exception as e:
        print(f"Error logging email to file: {e}")
        
    msg = Message(subject, recipients=[recipient])
    msg.html = html_body
    
    def send_async_email(app, msg):
        with app.app_context():
            try:
                mail.send(msg)
            except Exception as e:
                app.logger.warning(f"SMTP mail send failed (expected if credentials are dummy): {e}")
                print(f"SMTP failed. Email saved to instance/emails/ instead.")

    thr = threading.Thread(target=send_async_email, args=(current_app._get_current_object(), msg))
    thr.start()
    return thr

# Helper to generate token
def generate_token(email, salt):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return serializer.dumps(email, salt=salt)

# Helper to verify token
def confirm_token(token, salt, expiration=3600):
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = serializer.loads(token, salt=salt, max_age=expiration)
        return email
    except Exception:
        return False

# Initialize Default Categories for User
def seed_default_categories(user_id):
    defaults = [
        ('Food', 'expense', '#ff6b6b'),
        ('Grocery', 'expense', '#feca57'),
        ('Fuel', 'expense', '#ff9f43'),
        ('Shopping', 'expense', '#ff9ff3'),
        ('Entertainment', 'expense', '#54a0ff'),
        ('Travel', 'expense', '#5f27cd'),
        ('Rent', 'expense', '#48dbfb'),
        ('Internet', 'expense', '#1dd1a1'),
        ('Electricity', 'expense', '#00d2d3'),
        ('Water', 'expense', '#2e86de'),
        ('Healthcare', 'expense', '#ff4d4d'),
        ('Education', 'expense', '#a55eee'),
        ('Salary', 'income', '#10ac84'),
        ('Investment', 'income', '#2ecc71'),
        ('Business', 'income', '#3498db'),
        ('EMI', 'expense', '#34495e'),
        ('Insurance', 'expense', '#9b59b6'),
        ('Other', 'expense', '#95a5a6')
    ]
    for name, cat_type, color in defaults:
        cat = Category(user_id=user_id, name=name, type=cat_type, color=color)
        db.session.add(cat)
    db.session.commit()

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    form = RegistrationForm()
    if form.validate_on_submit():
        # Create User instance
        user = User(
            first_name=form.first_name.data,
            last_name=form.last_name.data,
            username=form.username.data,
            email=form.email.data,
            mobile=form.mobile.data
        )
        user.set_password(form.password.data)
        
        # Handle profile picture upload
        if form.profile_pic.data and not isinstance(form.profile_pic.data, str) and form.profile_pic.data.filename:
            file = form.profile_pic.data
            ext = file.filename.split('.')[-1].lower()
            filename = f"{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], 'profiles', filename)
            file.save(filepath)
            user.profile_pic = f"profiles/{filename}"
        else:
            user.profile_pic = 'profiles/default.png'
            
        db.session.add(user)
        db.session.commit()
        
        # Seed default categories
        seed_default_categories(user.id)
        
        # Send Verification Email
        token = generate_token(user.email, salt='email-confirm')
        confirm_url = url_for('auth.confirm_email', token=token, _external=True)
        html = render_template('auth/email_verification.html', user=user, confirm_url=confirm_url)
        send_email_helper('Confirm Your Email Address', user.email, html)
        
        flash('Registration successful! A verification link has been sent to your email. (You can also find it logged in instance/emails/)', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/register.html', title='Register', form=form)

@auth.route('/confirm/<token>')
def confirm_email(token):
    email = confirm_token(token, salt='email-confirm')
    if not email:
        flash('The confirmation link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.login'))
        
    user = User.query.filter_by(email=email).first_or_404()
    if user.email_verified:
        flash('Email already verified. Please log in.', 'info')
    else:
        user.email_verified = True
        db.session.commit()
        flash('You have confirmed your account. Thank you!', 'success')
        
    return redirect(url_for('auth.login'))

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        # Find user by username or email
        user = User.query.filter((User.email == form.username_or_email.data) | 
                                 (User.username == form.username_or_email.data)).first()
        
        ip_addr = request.remote_addr or '127.0.0.1'
        user_agt = request.headers.get('User-Agent')
        
        if user:
            # Check lockout status
            if user.is_locked_out():
                time_left = user.lockout_until - datetime.utcnow()
                minutes_left = int(time_left.total_seconds() / 60) + 1
                flash(f'Your account is locked out due to too many failed attempts. Try again in {minutes_left} minutes.', 'danger')
                
                # Log login history
                history = LoginHistory(user_id=user.id, ip_address=ip_addr, status='Locked Out', user_agent=user_agt)
                db.session.add(history)
                db.session.commit()
                return render_template('auth/login.html', title='Login', form=form)
            
            # Check password
            if user.check_password(form.password.data):
                # Successful login
                user.reset_lockout()
                login_user(user, remember=form.remember.data)
                
                # Log login history
                history = LoginHistory(user_id=user.id, ip_address=ip_addr, status='Success', user_agent=user_agt)
                db.session.add(history)
                db.session.commit()
                
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(url_for('main.dashboard'))
            else:
                # Failed login
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= 5:
                    user.lockout_until = datetime.utcnow() + timedelta(minutes=15)
                    status = 'Locked Out'
                    flash('Your account has been locked for 15 minutes due to 5 failed attempts.', 'danger')
                else:
                    status = 'Failed'
                    flash('Invalid username/email or password.', 'danger')
                
                history = LoginHistory(user_id=user.id, ip_address=ip_addr, status=status, user_agent=user_agt)
                db.session.add(history)
                db.session.commit()
        else:
            flash('Invalid username/email or password.', 'danger')
            
    return render_template('auth/login.html', title='Login', form=form)

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    profile_form = UpdateProfileForm(current_user, obj=current_user)
    password_form = ChangePasswordForm()
    
    # Determine which form is submitted
    if 'first_name' in request.form and profile_form.validate_on_submit():
        current_user.first_name = profile_form.first_name.data
        current_user.last_name = profile_form.last_name.data
        current_user.username = profile_form.username.data
        current_user.email = profile_form.email.data
        current_user.mobile = profile_form.mobile.data
        
        # Handle profile photo upload
        if profile_form.profile_pic.data and not isinstance(profile_form.profile_pic.data, str) and profile_form.profile_pic.data.filename:
            file = profile_form.profile_pic.data
            ext = file.filename.split('.')[-1].lower()
            filename = f"user_{current_user.id}_{uuid.uuid4().hex}.{ext}"
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], 'profiles', filename)
            
            # Delete old image if not default
            if current_user.profile_pic != 'profiles/default.png':
                old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], current_user.profile_pic)
                if os.path.exists(old_path):
                    try:
                        os.remove(old_path)
                    except Exception as e:
                        current_app.logger.error(f"Error removing old photo: {e}")
                        
            file.save(filepath)
            current_user.profile_pic = f"profiles/{filename}"
            
        db.session.commit()
        flash('Your profile details have been updated.', 'success')
        return redirect(url_for('auth.profile'))
        
    elif 'old_password' in request.form and password_form.validate_on_submit():
        if current_user.check_password(password_form.old_password.data):
            current_user.set_password(password_form.new_password.data)
            db.session.commit()
            flash('Your password has been changed successfully.', 'success')
            return redirect(url_for('auth.profile'))
        else:
            flash('Current password is incorrect.', 'danger')
            
    # Populate forms if GET request
    if request.method == 'GET':
        profile_form.first_name.data = current_user.first_name
        profile_form.last_name.data = current_user.last_name
        profile_form.username.data = current_user.username
        profile_form.email.data = current_user.email
        profile_form.mobile.data = current_user.mobile

    # View user's login history
    history_records = LoginHistory.query.filter_by(user_id=current_user.id).order_by(LoginHistory.login_time.desc()).limit(10).all()
    
    return render_template(
        'profile/view.html',
        title='User Profile',
        profile_form=profile_form,
        password_form=password_form,
        history=history_records
    )

@auth.route('/profile/delete', methods=['POST'])
@login_required
def delete_account():
    # Double check if csrf is valid (automatically handled by flask-wtf if form exists, or let's check manual csrf)
    user = User.query.get(current_user.id)
    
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
    logout_user()
    flash('Your account has been permanently deleted.', 'success')
    return redirect(url_for('auth.login'))

@auth.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        token = generate_token(user.email, salt='password-reset')
        
        # Save reset token to DB
        reset_token_entry = PasswordResetToken(
            user_id=user.id,
            token=token,
            expires_at=datetime.utcnow() + timedelta(hours=1)
        )
        db.session.add(reset_token_entry)
        db.session.commit()
        
        reset_url = url_for('auth.reset_token', token=token, _external=True)
        html = render_template('auth/email_reset.html', user=user, reset_url=reset_url)
        send_email_helper('Password Reset Request', user.email, html)
        
        flash('An email with instructions to reset your password has been sent. Check instance/emails/ if offline.', 'info')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/forgot_password.html', title='Forgot Password', form=form)

@auth.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_token(token):
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
        
    # Check in DB if token exists and is valid
    token_entry = PasswordResetToken.query.filter_by(token=token, used=False).first()
    if not token_entry or token_entry.expires_at < datetime.utcnow():
        flash('That is an invalid or expired token', 'danger')
        return redirect(url_for('auth.forgot_password'))
        
    email = confirm_token(token, salt='password-reset')
    if not email:
        flash('That is an invalid or expired token', 'danger')
        return redirect(url_for('auth.forgot_password'))
        
    user = User.query.filter_by(email=email).first()
    if not user:
        flash('User account not found', 'danger')
        return redirect(url_for('auth.forgot_password'))
        
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        token_entry.used = True
        db.session.commit()
        flash('Your password has been reset! You are now able to log in.', 'success')
        return redirect(url_for('auth.login'))
        
    return render_template('auth/reset_password.html', title='Reset Password', form=form)
