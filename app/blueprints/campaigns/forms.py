from flask_wtf import FlaskForm
from wtforms import (
    StringField, TextAreaField, SelectField, DateTimeLocalField, SubmitField
)
from wtforms.validators import DataRequired, Length, Optional

_DT = "%Y-%m-%dT%H:%M"


class CampaignForm(FlaskForm):
    name = StringField("Campaign name", validators=[DataRequired(), Length(max=200)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=2000)])

    template_id = SelectField("Simulation template", coerce=int, validators=[DataRequired()])
    sender_id = SelectField("Sender account", coerce=int, validators=[Optional()])

    authorization_reference = StringField(
        "Authorization reference", validators=[DataRequired(), Length(max=200)]
    )
    authorized_by = StringField(
        "Authorized by", validators=[DataRequired(), Length(max=200)]
    )
    authorized_scope = TextAreaField(
        "Authorized scope", validators=[DataRequired(), Length(max=2000)]
    )

    start_at = DateTimeLocalField("Start", format=_DT, validators=[Optional()])
    end_at = DateTimeLocalField("End", format=_DT, validators=[Optional()])
    expires_at = DateTimeLocalField("Links expire at", format=_DT, validators=[Optional()])

    submit = SubmitField("Save campaign")
