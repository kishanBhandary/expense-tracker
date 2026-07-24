from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, FloatField, TextAreaField, DateField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional
from datetime import date

class IncomeForm(FlaskForm):
    amount = FloatField('Amount', validators=[
        DataRequired(),
        NumberRange(min=0.01, message="Amount must be greater than 0")
    ])
    source = StringField('Source', validators=[
        DataRequired(),
        Length(min=2, max=100, message="Source must be between 2 and 100 characters")
    ])
    description = TextAreaField('Description', validators=[
        Optional(),
        Length(max=500, message="Description must be under 500 characters")
    ])
    date = DateField('Date', default=date.today, validators=[DataRequired()])
    submit = SubmitField('Save Income')


class ExpenseForm(FlaskForm):
    amount = FloatField('Amount', validators=[
        DataRequired(),
        NumberRange(min=0.01, message="Amount must be greater than 0")
    ])
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
    description = TextAreaField('Description', validators=[
        Optional(),
        Length(max=500, message="Description must be under 500 characters")
    ])
    date = DateField('Date', default=date.today, validators=[DataRequired()])
    receipt_image = FileField('Receipt Image (Optional)', validators=[
        FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Images only!')
    ])
    submit = SubmitField('Save Expense')


class CategoryForm(FlaskForm):
    name = StringField('Category Name', validators=[
        DataRequired(),
        Length(min=2, max=50, message="Category name must be between 2 and 50 characters")
    ])
    type = SelectField('Type', choices=[
        ('expense', 'Expense Category'),
        ('income', 'Income Category')
    ], validators=[DataRequired()])
    color = StringField('Category Color', validators=[DataRequired()])
    submit = SubmitField('Save Category')
