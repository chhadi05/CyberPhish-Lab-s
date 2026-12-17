from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Optional

from app.security.validators import LenientEmail


class ParticipantForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), LenientEmail(), Length(max=255)])
    first_name = StringField("First name", validators=[Optional(), Length(max=120)])
    last_name = StringField("Last name", validators=[Optional(), Length(max=120)])
    department = StringField("Department", validators=[Optional(), Length(max=160)])
    consent_reference = StringField("Consent / authorization reference",
                                    validators=[Optional(), Length(max=160)])
    notes = TextAreaField("Notes", validators=[Optional(), Length(max=1000)])
    submit = SubmitField("Save participant")


class ImportForm(FlaskForm):
    file = FileField("CSV file", validators=[
        FileRequired(), FileAllowed(["csv"], "CSV files only.")])
    submit = SubmitField("Import")
