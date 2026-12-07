"""
Authentication blueprint for SWAPSPACE (register, login, logout).

Every data change uses a POST form protected by a CSRF token, stores passwords
only as Werkzeug salted hashes, and blocks suspended accounts from logging in.
"""

from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from flask_wtf import FlaskForm
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import PasswordField, StringField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError

from extensions import db
from models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _strip_text(value):
    """Trim leading and trailing spaces from text inputs before validation."""
    return value.strip() if isinstance(value, str) else value


def _is_safe_next_url(target):
    """Allow post-login redirects only to relative paths on this same site."""
    if not target:
        return False
    if target.startswith("//") or "\\" in target:
        return False
    parsed = urlparse(target)
    return parsed.scheme == "" and parsed.netloc == "" and target.startswith("/")


class RegisterForm(FlaskForm):
    """Registration form with inline field validation."""

    name = StringField(
        "Full name",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Enter your name."),
            Length(min=2, max=100, message="Name must be between 2 and 100 characters."),
        ],
        render_kw={"autocomplete": "name"},
    )
    email = StringField(
        "Email address",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Enter your email address."),
            Email(message="Enter a valid email address."),
            Length(max=255, message="Email address is too long."),
        ],
        render_kw={"autocomplete": "email"},
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Create a password."),
            Length(min=8, max=128, message="Password must be at least 8 characters."),
        ],
        render_kw={"autocomplete": "new-password"},
    )
    confirm_password = PasswordField(
        "Confirm password",
        validators=[
            DataRequired(message="Re-enter your password."),
            EqualTo("password", message="Passwords do not match."),
        ],
        render_kw={"autocomplete": "new-password"},
    )

    def validate_name(self, field):
        """Ensure the trimmed display name has at least 2 characters."""
        if len((field.data or "").strip()) < 2:
            raise ValidationError("Name must be at least 2 characters.")

    def validate_email(self, field):
        """Ensure emails are unique after trimming whitespace and lowercasing."""
        normalized = (field.data or "").strip().lower()
        if not normalized:
            return
        existing_id = db.session.execute(
            db.select(User.id).where(User.email == normalized)
        ).scalar_one_or_none()
        if existing_id is not None:
            raise ValidationError("An account with this email address already exists.")


class LoginForm(FlaskForm):
    """Login form with inline field validation."""

    email = StringField(
        "Email address",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Enter your email address."),
            Email(message="Enter a valid email address."),
        ],
        render_kw={"autocomplete": "email"},
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Enter your password."),
        ],
        render_kw={"autocomplete": "current-password"},
    )


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Create a new local user account and start an authenticated session."""
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = RegisterForm()
    if form.validate_on_submit():
        normalized_email = form.email.data.strip().lower()
        user = User(
            name=form.name.data.strip(),
            email=normalized_email,
            password_hash=generate_password_hash(form.password.data),
        )
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            form.email.errors.append("An account with this email address already exists.")
            return render_template("auth/register.html", form=form), 400

        login_user(user)
        flash("Account created. Welcome to SWAPSPACE.", "success")
        return redirect(url_for("main.home"))

    status_code = 400 if request.method == "POST" else 200
    return render_template("auth/register.html", form=form), status_code


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing user, blocking suspended accounts."""
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    form = LoginForm()
    next_url = request.args.get("next") or request.form.get("next") or ""

    if form.validate_on_submit():
        normalized_email = form.email.data.strip().lower()
        user = db.session.execute(
            db.select(User).where(User.email == normalized_email)
        ).scalar_one_or_none()

        if user is None or not check_password_hash(user.password_hash, form.password.data):
            flash("Incorrect email address or password.", "danger")
            return render_template("auth/login.html", form=form, next_url=next_url), 401

        if user.is_suspended:
            flash("Your account has been suspended and cannot log in.", "danger")
            return render_template("auth/login.html", form=form, next_url=next_url), 403

        login_user(user)
        flash("You are now logged in.", "success")
        if _is_safe_next_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.home"))

    status_code = 400 if request.method == "POST" else 200
    return render_template("auth/login.html", form=form, next_url=next_url), status_code


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """End the current user's session via a CSRF-protected POST request."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))
