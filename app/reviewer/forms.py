from flask_wtf import FlaskForm
from wtforms import TextAreaField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length


class ReviewForm(FlaskForm):
    comments = TextAreaField('Review Comments', validators=[
        DataRequired(),
        Length(min=20, max=10000,
               message='Comments must be between 20 and 10000 characters.')
    ])
    decision = SelectField('Decision', choices=[
        ('Accept', 'Accept'),
        ('Minor Revision', 'Minor Revision'),
        ('Major Revision', 'Major Revision'),
        ('Reject', 'Reject'),
    ], validators=[DataRequired()])
    submit = SubmitField('Submit Review')
