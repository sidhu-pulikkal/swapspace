"""
Profile blueprint for SWAPSPACE (edit profile, map area picker, public profile).

Public profiles never expose email addresses or phone numbers.
"""

import re

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from sqlalchemy.orm import selectinload
from wtforms import StringField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from extensions import db
from models import Review, User
from routes.reviews import compute_trust_summary
from utils import (
    MANGALURU_AREA_PRESETS,
    MANGALURU_DEFAULT_LAT,
    MANGALURU_DEFAULT_LNG,
    parse_indian_mobile_digits,
    round_coord,
)

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")

_PHONE_PATTERN = re.compile(r"^[0-9+\-\s()]{7,20}$")


def _strip_text(value):
    """Trim leading and trailing spaces from string inputs."""
    return value.strip() if isinstance(value, str) else value


class ProfileForm(FlaskForm):
    """Form for editing the logged-in user's profile and approximate location."""

    name = StringField(
        "Full name",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Enter your name."),
            Length(min=2, max=100, message="Name must be between 2 and 100 characters."),
        ],
    )
    phone = StringField(
        "Phone number (optional)",
        filters=[_strip_text],
        validators=[
            Optional(),
            Length(min=7, max=20, message="Phone number must be between 7 and 20 characters."),
        ],
    )
    area_label = StringField(
        "Neighbourhood or area",
        filters=[_strip_text],
        validators=[
            Optional(),
            Length(max=120, message="Area label must be 120 characters or fewer."),
        ],
    )
    latitude = StringField("Latitude", filters=[_strip_text], validators=[Optional()])
    longitude = StringField("Longitude", filters=[_strip_text], validators=[Optional()])

    def validate_name(self, field):
        if len((field.data or "").strip()) < 2:
            raise ValidationError("Name must be at least 2 characters.")

    def validate_phone(self, field):
        if field.data and not _PHONE_PATTERN.match(field.data):
            raise ValidationError("Enter a valid phone number using digits, spaces, + or -.")

    def validate_latitude(self, field):
        if not field.data:
            return
        try:
            lat = float(field.data)
        except ValueError as exc:
            raise ValidationError("Latitude must be a valid number.") from exc
        if lat < -90 or lat > 90:
            raise ValidationError("Latitude must be between -90 and 90.")

    def validate_longitude(self, field):
        if not field.data:
            return
        try:
            lng = float(field.data)
        except ValueError as exc:
            raise ValidationError("Longitude must be a valid number.") from exc
        if lng < -180 or lng > 180:
            raise ValidationError("Longitude must be between -180 and 180.")

    def validate(self, extra_validators=None):
        ok = super().validate(extra_validators=extra_validators)
        lat_val = (self.latitude.data or "").strip()
        lng_val = (self.longitude.data or "").strip()
        if bool(lat_val) != bool(lng_val):
            self.latitude.errors.append(
                "Choose a point on the map so both latitude and longitude are set."
            )
            ok = False
        return ok


@profile_bp.route("/edit", methods=["GET", "POST"])
@login_required
def edit():
    """Edit the signed-in user's own profile and approximate map location."""
    form = ProfileForm()

    if request.method == "GET":
        form.name.data = current_user.name
        form.phone.data = current_user.phone or ""
        form.area_label.data = current_user.area_label or ""
        form.latitude.data = (
            f"{current_user.latitude:.6f}" if current_user.latitude is not None else ""
        )
        form.longitude.data = (
            f"{current_user.longitude:.6f}" if current_user.longitude is not None else ""
        )

    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.phone = form.phone.data or None
        current_user.area_label = form.area_label.data or None

        lat_rounded = round_coord(form.latitude.data)
        lng_rounded = round_coord(form.longitude.data)
        current_user.latitude = lat_rounded
        current_user.longitude = lng_rounded

        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile.public_profile", user_id=current_user.id))

    status_code = 400 if request.method == "POST" else 200
    return (
        render_template(
            "profile/edit.html",
            form=form,
            area_presets=MANGALURU_AREA_PRESETS,
            default_lat=MANGALURU_DEFAULT_LAT,
            default_lng=MANGALURU_DEFAULT_LNG,
        ),
        status_code,
    )


@profile_bp.route("/phone", methods=["POST"])
@login_required
def save_phone():
    """Save a +91 10-digit mobile number to the signed-in user's profile."""
    wants_json = (
        request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or request.accept_mimetypes.best == "application/json"
    )
    formatted, err = parse_indian_mobile_digits(request.form.get("phone_digits"))
    if err:
        if wants_json:
            return jsonify({"ok": False, "error": err}), 400
        flash(err, "warning")
        return redirect(url_for("profile.edit"))

    current_user.phone = formatted
    db.session.commit()

    if wants_json:
        return jsonify({"ok": True, "phone": current_user.phone}), 200
    flash("Phone number saved.", "success")
    return redirect(url_for("profile.public_profile", user_id=current_user.id))


@profile_bp.route("/<int:user_id>")
def public_profile(user_id):
    """Show a user's public profile without ever displaying email or phone."""
    profile_user = db.session.get(User, user_id)
    if profile_user is None or profile_user.is_suspended:
        abort(404)

    trust = compute_trust_summary(profile_user.id)
    reviews_received = (
        db.session.execute(
            db.select(Review)
            .options(selectinload(Review.reviewer))
            .where(Review.reviewee_id == profile_user.id)
            .order_by(Review.created_at.desc(), Review.id.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )

    is_own_profile = current_user.is_authenticated and current_user.id == profile_user.id
    return render_template(
        "profile/public.html",
        profile_user=profile_user,
        is_own_profile=is_own_profile,
        trust=trust,
        reviews_received=reviews_received,
    )
