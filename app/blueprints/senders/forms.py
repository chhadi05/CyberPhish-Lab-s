from flask_wtf import FlaskForm
from wtforms import (
    StringField, IntegerField, SelectField, BooleanField, PasswordField, SubmitField
)
from wtforms.validators import DataRequired, Length, Optional, NumberRange

from app.security.validators import LenientEmail


class SenderForm(FlaskForm):
    name = StringField("Profile name", validators=[DataRequired(), Length(max=160)])
    sender_type = SelectField(
        "Type", choices=[("smtp", "SMTP"), ("gmail", "Gmail (OAuth)")],
        validators=[DataRequired()],
    )
    from_name = StringField("From name", validators=[Optional(), Length(max=160)])
    from_email = StringField("From email", validators=[DataRequired(), LenientEmail(), Length(max=255)])

    # SMTP-only
    smtp_host = StringField("SMTP host", validators=[Optional(), Length(max=255)])
    smtp_port = IntegerField("SMTP port", validators=[Optional(), NumberRange(min=1, max=65535)])
    smtp_username = StringField("SMTP username", validators=[Optional(), Length(max=255)])
    smtp_password = PasswordField("SMTP password", validators=[Optional(), Length(max=512)])
    use_starttls = BooleanField("Use STARTTLS", default=True)
    use_ssl = BooleanField("Use SSL (implicit TLS)")

    submit = SubmitField("Save sender")

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators)
        if self.sender_type.data == "smtp" and not self.smtp_host.data:
            self.smtp_host.errors.append("SMTP host is required for an SMTP sender.")
            ok = False
        return ok
