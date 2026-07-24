from flask_wtf import FlaskForm
from wtforms import FloatField, SelectField, SubmitField
from wtforms.validators import DataRequired, NumberRange
from datetime import datetime

class BudgetForm(FlaskForm):
    category_id = SelectField('Budget Target', coerce=int, validators=[DataRequired()])
    amount = FloatField('Budget Amount', validators=[
        DataRequired(),
        NumberRange(min=0.01, message="Amount must be greater than 0")
    ])
    month = SelectField('Month', coerce=int, choices=[
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December')
    ], validators=[DataRequired()])
    year = SelectField('Year', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Save Budget')

    def __init__(self, *args, **kwargs):
        super(BudgetForm, self).__init__(*args, **kwargs)
        current_year = datetime.utcnow().year
        self.year.choices = [(y, str(y)) for y in range(current_year - 1, current_year + 5)]
