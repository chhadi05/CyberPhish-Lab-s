from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SubmitField
from wtforms.validators import DataRequired, Length, Optional


class TemplateForm(FlaskForm):
    name = StringField("Template name", validators=[DataRequired(), Length(max=160)])
    category = StringField("Category", validators=[Optional(), Length(max=80)])
    brand_label = StringField("Fictional brand label", validators=[Optional(), Length(max=120)])

    subject = StringField("Email subject", validators=[DataRequired(), Length(max=255)])
    email_body = TextAreaField("Email body (HTML)", validators=[DataRequired()])
    scenario = TextAreaField("Scenario notes", validators=[Optional(), Length(max=2000)])

    landing_headline = StringField("Landing headline", validators=[DataRequired(), Length(max=200)])
    landing_body = TextAreaField("Educational landing body (HTML)", validators=[DataRequired()])
    awareness_message = TextAreaField("Awareness takeaway", validators=[Optional(), Length(max=1000)])

    submit = SubmitField("Save template")
