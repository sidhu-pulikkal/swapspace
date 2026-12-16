"""
Profile blueprint for SWAPSPACE (edit profile, map area picker, public profile).

Public profiles never expose email addresses or phone numbers.
"""

import re

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from sqlalchemy.orm import selectinload
from wtforms import SelectField, StringField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from extensions import db
from india_locations import (
    get_state_districts_map,
    is_valid_state,
    resolve_or_estimate_coordinates,
    state_select_choices,
    sync_district_choices,
    validate_indian_address_form,
)
from models import Review, User
from routes.reviews import compute_trust_summary
from utils import (
    DEFAULT_MAP_LAT,
    DEFAULT_MAP_LNG,
    parse_indian_mobile_digits,
)

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")

_PHONE_PATTERN = re.compile(r"^[0-9+\-\s()]{7,20}$")


def _strip_text(value):
    """Trim leading and trailing spaces from string inputs."""
    return value.strip() if isinstance(value, str) else value


class ProfileForm(FlaskForm):
    """Form for editing the logged-in user's profile and approximate location."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.state_ut.choices = state_select_choices()
        sync_district_choices(self)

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
    state_ut = SelectField("State / UT (optional)", choices=[], validate_choice=False)
    district = SelectField("District (optional)", choices=[], validate_choice=False)
    house_flat = StringField(
        "House / Flat no. (optional)",
        filters=[_strip_text],
        validators=[Optional(), Length(max=120)],
    )
    street = StringField(
        "Street (optional)",
        filters=[_strip_text],
        validators=[Optional(), Length(max=120)],
    )
    area_label = StringField(
        "Area / Locality (optional)",
        filters=[_strip_text],
        validators=[
            Optional(),
            Length(max=120, message="Area label must be 120 characters or fewer."),
        ],
    )
    landmark = StringField(
        "Landmark (optional)",
        filters=[_strip_text],
        validators=[Optional(), Length(max=120)],
    )
    pincode = StringField(
        "Pincode (optional)",
        filters=[_strip_text],
        validators=[Optional(), Length(max=10)],
    )
    latitude = StringField("Latitude (optional)", filters=[_strip_text], validators=[Optional()])
    longitude = StringField("Longitude (optional)", filters=[_strip_text], validators=[Optional()])

    def validate_name(self, field):
        if len((field.data or "").strip()) < 2:
            raise ValidationError("Name must be at least 2 characters.")

    def validate_phone(self, field):
        if field.data and not _PHONE_PATTERN.match(field.data):
            raise ValidationError("Enter a valid phone number using digits, spaces, + or -.")

    def validate(self, extra_validators=None):
        sync_district_choices(self)
        ok = super().validate(extra_validators=extra_validators)
        if not validate_indian_address_form(
            self, area_field_name="area_label", required=False
        ):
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
        if current_user.state_ut and is_valid_state(current_user.state_ut):
            form.state_ut.data = current_user.state_ut
            sync_district_choices(form)
            form.district.data = current_user.district or ""
        form.house_flat.data = current_user.house_flat or ""
        form.street.data = current_user.street or ""
        form.area_label.data = current_user.area_label or ""
        form.landmark.data = current_user.landmark or ""
        form.pincode.data = current_user.pincode or ""
        form.latitude.data = (
            f"{current_user.latitude:.6f}" if current_user.latitude is not None else ""
        )
        form.longitude.data = (
            f"{current_user.longitude:.6f}" if current_user.longitude is not None else ""
        )

    if form.validate_on_submit():
        current_user.name = form.name.data.strip()
        current_user.phone = form.phone.data or None
        current_user.state_ut = form.state_ut.data or None
        current_user.district = form.district.data or None
        current_user.house_flat = form.house_flat.data or None
        current_user.street = form.street.data or None
        current_user.area_label = form.area_label.data or None
        current_user.landmark = form.landmark.data or None
        current_user.pincode = form.pincode.data or None

        lat_rounded, lng_rounded, _estimated = resolve_or_estimate_coordinates(
            form.latitude.data,
            form.longitude.data,
            state_ut=form.state_ut.data,
            district=form.district.data,
            locality=form.area_label.data,
            pincode=form.pincode.data,
            street=form.street.data,
            allow_external=not bool(current_app.config.get("TESTING")),
            require_result=False,
        )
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
            districts_map=get_state_districts_map(),
            default_lat=DEFAULT_MAP_LAT,
            default_lng=DEFAULT_MAP_LNG,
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
