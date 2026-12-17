from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Length, Optional

from app.models.user import Role
from app.security.validators import LenientEmail

_ROLE_CHOICES = [(r, Role.LABELS[r]) for r in Role.ALL]


class UserForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), LenientEmail(), Length(max=255)])
    full_name = StringField("Full name", validators=[Optional(), Length(max=255)])
    role = SelectField("Role", choices=_ROLE_CHOICES, validators=[DataRequired()])
    password = PasswordField("Temporary password", validators=[DataRequired(), Length(max=256)])
    submit = SubmitField("Create user")


class EditUserForm(FlaskForm):
    full_name = StringField("Full name", validators=[Optional(), Length(max=255)])
    role = SelectField("Role", choices=_ROLE_CHOICES, validators=[DataRequired()])
    is_active = BooleanField("Active")
    new_password = PasswordField("Reset password (optional)", validators=[Optional(), Length(max=256)])
    submit = SubmitField("Save changes")
