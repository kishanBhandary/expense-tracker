from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError, Regexp
from app.models import User

class RegistrationForm(FlaskForm):
    first_name = StringField('First Name', validators=[
        DataRequired(), Length(min=2, max=50),
        Regexp(r'^[a-zA-Z]+$', message="First name must contain only letters")
    ])
    last_name = StringField('Last Name', validators=[
        DataRequired(), Length(min=2, max=50),
        Regexp(r'^[a-zA-Z]+$', message="Last name must contain only letters")
    ])
    username = StringField('Username', validators=[
        DataRequired(), Length(min=3, max=50),
        Regexp(r'^[a-zA-Z0-9_]+$', message="Username must contain only letters, numbers, and underscores")
    ])
    email = StringField('Email Address', validators=[DataRequired(), Email(), Length(max=100)])
    mobile = StringField('Mobile Number', validators=[
        DataRequired(), Length(min=10, max=15),
        Regexp(r'^\+?[0-9]+$', message="Mobile number must contain only digits and optional '+' prefix")
    ])
    password = PasswordField('Password', validators=[
        DataRequired(), Length(min=8, message="Password must be at least 8 characters long"),
        Regexp(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]+$',
               message="Password must include uppercase, lowercase, number, and special character")
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(), EqualTo('password', message="Passwords must match")
    ])
    profile_pic = FileField('Profile Picture (Optional)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    accept_terms = BooleanField('I accept the Terms & Conditions', validators=[DataRequired(message="You must accept terms to register")])
    submit = SubmitField('Sign Up')

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data).first()
        if user:
            raise ValidationError('That username is already taken. Please choose a different one.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('That email is already registered. Please log in or reset your password.')


class LoginForm(FlaskForm):
    username_or_email = StringField('Email or Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')


class RequestResetForm(FlaskForm):
    email = StringField('Email Address', validators=[DataRequired(), Email(), Length(max=100)])
    submit = SubmitField('Request Password Reset')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if not user:
            raise ValidationError('There is no account with that email. You must register first.')


class ResetPasswordForm(FlaskForm):
    password = PasswordField('New Password', validators=[
        DataRequired(), Length(min=8, message="Password must be at least 8 characters long"),
        Regexp(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]+$',
               message="Password must include uppercase, lowercase, number, and special character")
    ])
    confirm_password = PasswordField('Confirm Password', validators=[
        DataRequired(), EqualTo('password', message="Passwords must match")
    ])
    submit = SubmitField('Reset Password')


class UpdateProfileForm(FlaskForm):
    first_name = StringField('First Name', validators=[
        DataRequired(), Length(min=2, max=50),
        Regexp(r'^[a-zA-Z]+$', message="First name must contain only letters")
    ])
    last_name = StringField('Last Name', validators=[
        DataRequired(), Length(min=2, max=50),
        Regexp(r'^[a-zA-Z]+$', message="Last name must contain only letters")
    ])
    username = StringField('Username', validators=[
        DataRequired(), Length(min=3, max=50),
        Regexp(r'^[a-zA-Z0-9_]+$', message="Username must contain only letters, numbers, and underscores")
    ])
    email = StringField('Email Address', validators=[DataRequired(), Email(), Length(max=100)])
    mobile = StringField('Mobile Number', validators=[
        DataRequired(), Length(min=10, max=15),
        Regexp(r'^\+?[0-9]+$', message="Mobile number must contain only digits")
    ])
    profile_pic = FileField('Update Profile Picture', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    submit = SubmitField('Update Profile')

    def __init__(self, current_user, *args, **kwargs):
        super(UpdateProfileForm, self).__init__(*args, **kwargs)
        self.current_user = current_user

    def validate_username(self, username):
        if username.data != self.current_user.username:
            user = User.query.filter_by(username=username.data).first()
            if user:
                raise ValidationError('That username is already taken. Please choose a different one.')

    def validate_email(self, email):
        if email.data != self.current_user.email:
            user = User.query.filter_by(email=email.data).first()
            if user:
                raise ValidationError('That email is already registered.')


class ChangePasswordForm(FlaskForm):
    old_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[
        DataRequired(), Length(min=8, message="Password must be at least 8 characters long"),
        Regexp(r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])[A-Za-z\d@$!%*?&]+$',
               message="Password must include uppercase, lowercase, number, and special character")
    ])
    confirm_password = PasswordField('Confirm New Password', validators=[
        DataRequired(), EqualTo('new_password', message="Passwords must match")
    ])
    submit = SubmitField('Change Password')
