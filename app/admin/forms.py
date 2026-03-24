from flask_wtf import FlaskForm
from wtforms import SelectField, SubmitField, StringField
from wtforms.validators import DataRequired


class AssignReviewerForm(FlaskForm):
    reviewer_id = SelectField('Select Reviewer', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Assign Reviewer')


class UpdateStatusForm(FlaskForm):
    status = SelectField('Update Status', choices=[
        ('Submitted', 'Submitted'),
        ('Under Review', 'Under Review'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
    ], validators=[DataRequired()])
    submit = SubmitField('Update Status')


class UserSearchForm(FlaskForm):
    search = StringField('Search')
    role = SelectField('Filter by Role', choices=[
        ('', 'All Roles'),
        ('author', 'Author'),
        ('reviewer', 'Reviewer'),
        ('admin', 'Admin'),
    ])
    submit = SubmitField('Search')
