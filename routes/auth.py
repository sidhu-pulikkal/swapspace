"""
Authentication blueprint for SWAPSPACE (register, login, logout).

Every data change uses a POST form protected by a CSRF token, stores passwords
only as Werkzeug salted hashes, and blocks suspended accounts from logging in.
"""

from datetime import timedelta
import secrets
from urllib.parse import urlparse

from authlib.integrations.flask_client import OAuthError
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user
import requests
from flask_wtf import FlaskForm
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import BooleanField, PasswordField, StringField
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
    remember_me = BooleanField("Keep me logged in for 30 days", default=True)


def _start_user_session(user, remember=True):
    """Sign the user in, persisting the session for 30 days when remember is enabled."""
    should_remember = bool(remember)
    session.permanent = should_remember
    if should_remember:
        duration = current_app.config.get("REMEMBER_COOKIE_DURATION", timedelta(days=30))
        login_user(user, remember=True, duration=duration)
    else:
        login_user(user, remember=False)
        cookie_name = current_app.config.get("REMEMBER_COOKIE_NAME", "remember_token")
        if cookie_name in request.cookies:
            session["_remember"] = "clear"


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

        _start_user_session(user, remember=True)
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

        _start_user_session(user, remember=bool(form.remember_me.data))
        flash("You are now logged in.", "success")
        if _is_safe_next_url(next_url):
            return redirect(next_url)
        return redirect(url_for("main.home"))

    status_code = 400 if request.method == "POST" else 200
    return render_template("auth/login.html", form=form, next_url=next_url), status_code


def _clean_google_display_name(raw_name, email):
    """Derive a clean display name (2 to 100 chars) from Google profile claims."""
    candidate = (raw_name or "").strip()[:100]
    if len(candidate) >= 2:
        return candidate
    prefix = (email.split("@")[0] or "").strip()[:100]
    if len(prefix) >= 2:
        return prefix
    return "SWAPSPACE Member"


@auth_bp.route("/google")
def google_login():
    """Start real Google OAuth 2.0 / OpenID Connect sign-in."""
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    google_client = current_app.extensions.get("swapspace_google_oauth")
    if google_client is None:
        flash("Google sign-in is not configured on this server yet.", "warning")
        return redirect(url_for("auth.login"))

    next_url = request.args.get("next") or ""
    if _is_safe_next_url(next_url):
        session["oauth_next"] = next_url
    else:
        session.pop("oauth_next", None)

    redirect_uri = (
        current_app.config.get("GOOGLE_REDIRECT_URI")
        or url_for("auth.google_callback", _external=True)
    )
    return google_client.authorize_redirect(redirect_uri, prompt="select_account")


@auth_bp.route("/google/callback")
def google_callback():
    """Verify Google OIDC response, match or create local account, and sign in."""
    if current_user.is_authenticated:
        return redirect(url_for("main.home"))

    google_client = current_app.extensions.get("swapspace_google_oauth")
    if google_client is None:
        flash("Google sign-in is not configured on this server yet.", "warning")
        return redirect(url_for("auth.login"))

    next_url = session.pop("oauth_next", "")

    try:
        token = google_client.authorize_access_token()
        userinfo = token.get("userinfo") or google_client.userinfo()
    except (OAuthError, requests.RequestException):
        flash("Google sign-in was cancelled or could not be verified. Please try again.", "warning")
        return redirect(url_for("auth.login"))

    normalized_email = ((userinfo or {}).get("email") or "").strip().lower()
    email_verified = bool((userinfo or {}).get("email_verified"))
    if not normalized_email or not email_verified:
        flash(
            "Google could not confirm a verified email address for this account.",
            "danger",
        )
        return redirect(url_for("auth.login"))

    user = db.session.execute(
        db.select(User).where(User.email == normalized_email)
    ).scalar_one_or_none()

    if user is not None:
        if user.is_suspended:
            flash("Your account has been suspended and cannot log in.", "danger")
            return redirect(url_for("auth.login"))
        _start_user_session(user, remember=True)
        flash("Logged in with Google.", "success")
    else:
        display_name = _clean_google_display_name((userinfo or {}).get("name"), normalized_email)
        # Store an unguessable random hash for OAuth-created accounts since password login is unused.
        user = User(
            name=display_name,
            email=normalized_email,
            password_hash=generate_password_hash(secrets.token_urlsafe(48)),
        )
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            user = db.session.execute(
                db.select(User).where(User.email == normalized_email)
            ).scalar_one()
            if user.is_suspended:
                flash("Your account has been suspended and cannot log in.", "danger")
                return redirect(url_for("auth.login"))
            _start_user_session(user, remember=True)
            flash("Logged in with Google.", "success")
        else:
            _start_user_session(user, remember=True)
            flash("Account created with Google. Welcome to SWAPSPACE.", "success")

    if _is_safe_next_url(next_url):
        return redirect(next_url)
    return redirect(url_for("main.home"))


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """End the current user's session via a CSRF-protected POST request."""
    session.pop("oauth_next", None)
    session.permanent = False
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))
