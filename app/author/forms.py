from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length


class PaperSubmissionForm(FlaskForm):
    title = StringField('Paper Title', validators=[
        DataRequired(),
        Length(min=5, max=300, message='Title must be between 5 and 300 characters.')
    ])
    abstract = TextAreaField('Abstract', validators=[
        DataRequired(),
        Length(min=50, max=5000, message='Abstract must be between 50 and 5000 characters.')
    ])
    keywords = StringField('Keywords (comma-separated)', validators=[
        DataRequired(),
        Length(max=500)
    ])
    paper_file = FileField('Upload Paper (PDF only)', validators=[
        FileRequired(message='Please select a PDF file to upload.'),
        FileAllowed(['pdf'], message='Only PDF files are allowed.')
    ])
    submit = SubmitField('Submit Paper')
