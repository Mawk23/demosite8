from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Regexp, Email
from wtforms import PasswordField
from wtforms.validators import EqualTo


class RegistrationForm(FlaskForm):
    """Form for registering a new user.

    Validators enforce: required fields, username pattern, email format, and bio length.
    """
    username = StringField(
        'Username',
        validators=[
            DataRequired(),
            Regexp(r'^[A-Za-z0-9_\-]{3,30}$', message='3-30 chars: letters, numbers, - or _')
        ]
    )

    email = StringField('Email', validators=[DataRequired(), Email(message='Invalid email')])

    bio = TextAreaField('Bio', validators=[Length(max=1000)])
    # Password fields: require a password and a confirmation match
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6, message='Password must be at least 6 characters')])
    confirm = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password', message='Passwords must match')])


class EditProfileForm(FlaskForm):
    """Form for editing an existing user's profile."""
    username = StringField(
        'Username',
        validators=[
            DataRequired(),
            Regexp(r'^[A-Za-z0-9_\-]{3,30}$', message='3-30 chars: letters, numbers, - or _')
        ]
    )
    email = StringField('Email', validators=[DataRequired(), Email(message='Invalid email')])
    bio = TextAreaField('Bio', validators=[Length(max=1000)])


class LoginForm(FlaskForm):
    """Simple login form: accepts username or email plus password."""
    username = StringField('Username or Email', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
