"""
Items blueprint for SWAPSPACE (create, edit, pause/resume, soft delete, photos, My items).

Every state-changing route requires a CSRF-protected POST and verifies that the
current user owns the item or is an admin (returning HTTP 403 otherwise).
"""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from sqlalchemy.orm import selectinload
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional, ValidationError

from extensions import db
from india_locations import (
    get_india_states,
    get_state_districts_map,
    is_valid_state,
    is_valid_state_district,
    resolve_or_estimate_coordinates,
    state_select_choices,
    sync_district_choices,
    validate_indian_address_form,
)
from models import ITEM_CATEGORIES, BorrowRequest, Item, ItemImage, Report, User
from routes.borrow import BorrowRequestForm
from routes.reviews import compute_trust_summary
from utils import (
    DEFAULT_MAP_LAT,
    DEFAULT_MAP_LNG,
    MAX_ITEM_PHOTOS,
    bounding_box,
    delete_uploaded_file,
    get_ist_timezone,
    haversine_km,
    paginate_list,
    save_verified_image,
    user_has_phone,
)

items_bp = Blueprint("items", __name__, url_prefix="/items")

_CONDITION_CHOICES = [
    ("like_new", "Like new"),
    ("good", "Good"),
    ("fair", "Fair"),
]
_MODE_CHOICES = [
    ("free", "Free"),
    ("paid", "Paid (per day)"),
]
_BORROW_LIMIT_CHOICES = [
    ("unlimited", "No limit"),
    ("limited", "Set maximum days"),
]


def _strip_text(value):
    """Trim leading and trailing spaces from string inputs."""
    return value.strip() if isinstance(value, str) else value


def _clean_rupee_text(value):
    """Normalise typed rupee amounts by removing ₹/Rs prefixes, commas, and spaces."""
    if not isinstance(value, str):
        return value
    cleaned = value.strip()
    for prefix in ("₹", "rs.", "rs"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :].strip()
    if cleaned.endswith("/-"):
        cleaned = cleaned[:-2].strip()
    return cleaned.replace(",", "")


def _check_item_owner_or_admin(item):
    """Abort with HTTP 403 if current_user is neither the item owner nor an admin."""
    if item.owner_id != current_user.id and current_user.role != "admin":
        abort(403)


def _parse_rupee_field(raw_text, *, max_amount, allow_zero, invalid_msg, range_msg):
    """Parse and validate a rupee text input into a 2-decimal Decimal or return an error."""
    try:
        amount = Decimal(raw_text).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None, invalid_msg
    too_low = amount < 0 if allow_zero else amount <= 0
    if too_low or amount > max_amount:
        return None, range_msg
    return amount, None


def _format_decimal_input(amount):
    """Format a saved Decimal rupee field cleanly for HTML text input pre-fill."""
    if amount is None:
        return ""
    if amount == int(amount):
        return str(int(amount))
    return f"{amount:.2f}"


class ItemForm(FlaskForm):
    """Form for creating and editing an item listing."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.state_ut.choices = state_select_choices()
        sync_district_choices(self)

    title = StringField(
        "Item title",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Enter an item title."),
            Length(min=3, max=120, message="Title must be between 3 and 120 characters."),
        ],
    )
    description = TextAreaField(
        "Description",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Describe the item and any borrowing notes."),
            Length(min=3, max=2000, message="Description must be between 3 and 2000 characters."),
        ],
    )
    category = SelectField(
        "Category",
        choices=[(c, c) for c in ITEM_CATEGORIES],
        validators=[DataRequired(message="Select a category.")],
    )
    condition = SelectField(
        "Condition",
        choices=_CONDITION_CHOICES,
        validators=[DataRequired(message="Select the item condition.")],
    )
    mode = SelectField(
        "Borrowing mode",
        choices=_MODE_CHOICES,
        validators=[DataRequired(message="Choose free or paid.")],
    )
    price_per_day = StringField(
        "Price per day (₹)",
        filters=[_clean_rupee_text],
        validators=[Optional()],
    )
    security_deposit = StringField(
        "Security deposit (₹, optional)",
        filters=[_clean_rupee_text],
        validators=[Optional()],
    )
    borrow_limit_type = SelectField(
        "Maximum borrow duration",
        choices=_BORROW_LIMIT_CHOICES,
        default="unlimited",
        validate_choice=False,
    )
    max_borrow_days = StringField(
        "Maximum days",
        filters=[_strip_text],
        validators=[Optional()],
    )
    state_ut = SelectField(
        "State / UT",
        choices=[],
        validate_choice=False,
    )
    district = SelectField(
        "District",
        choices=[],
        validate_choice=False,
    )
    house_flat = StringField(
        "House / Flat no.",
        filters=[_strip_text],
        validators=[Optional(), Length(max=120)],
    )
    street = StringField(
        "Street",
        filters=[_strip_text],
        validators=[Optional(), Length(max=120)],
    )
    area_label = StringField(
        "Area / Locality",
        filters=[_strip_text],
        validators=[Optional(), Length(max=120)],
    )
    landmark = StringField(
        "Landmark (optional)",
        filters=[_strip_text],
        validators=[Optional(), Length(max=120)],
    )
    pincode = StringField(
        "Pincode",
        filters=[_strip_text],
        validators=[Optional(), Length(max=10)],
    )
    latitude = StringField(
        "Latitude (optional)",
        filters=[_strip_text],
        validators=[Optional()],
    )
    longitude = StringField(
        "Longitude (optional)",
        filters=[_strip_text],
        validators=[Optional()],
    )

    def validate_title(self, field):
        if len((field.data or "").strip()) < 3:
            raise ValidationError("Title must be at least 3 characters.")

    def validate_description(self, field):
        if len((field.data or "").strip()) < 3:
            raise ValidationError("Description must be at least 3 characters.")

    def validate(self, extra_validators=None):
        sync_district_choices(self)
        ok = super().validate(extra_validators=extra_validators)
        raw_deposit = (self.security_deposit.data or "").strip()
        if self.mode.data == "paid":
            raw_price = (self.price_per_day.data or "").strip()
            if not raw_price:
                self.price_per_day.errors.append("Enter a daily price when mode is paid.")
                ok = False
            else:
                _, err = _parse_rupee_field(
                    raw_price,
                    max_amount=Decimal("50000"),
                    allow_zero=False,
                    invalid_msg="Enter a valid numeric daily price.",
                    range_msg="Daily price must be between ₹1 and ₹50,000.",
                )
                if err:
                    self.price_per_day.errors.append(err)
                    ok = False
        if raw_deposit:
            _, err = _parse_rupee_field(
                raw_deposit,
                max_amount=Decimal("100000"),
                allow_zero=True,
                invalid_msg="Enter a valid numeric security deposit.",
                range_msg="Security deposit must be between ₹0 and ₹1,00,000.",
            )
            if err:
                self.security_deposit.errors.append(err)
                ok = False

        raw_limit_type = self.borrow_limit_type.data
        raw_max_days = (self.max_borrow_days.data or "").strip()
        if raw_limit_type is None:
            raw_limit_type = "limited" if raw_max_days else "unlimited"
            self.borrow_limit_type.data = raw_limit_type

        if raw_limit_type not in ("unlimited", "limited"):
            self.borrow_limit_type.errors.append("Choose No limit or Set maximum days.")
            ok = False
        elif raw_limit_type == "limited":
            if not raw_max_days:
                self.max_borrow_days.errors.append(
                    "Enter the maximum number of days, or choose No limit."
                )
                ok = False
            else:
                try:
                    parsed_days = int(raw_max_days)
                except ValueError:
                    self.max_borrow_days.errors.append(
                        "Enter a whole number of days (for example, 5 or 14)."
                    )
                    ok = False
                else:
                    if parsed_days < 1 or parsed_days > 365:
                        self.max_borrow_days.errors.append(
                            "Maximum borrow days must be between 1 and 365 (or choose No limit)."
                        )
                        ok = False
        if not validate_indian_address_form(self, area_field_name="area_label", required=True):
            ok = False
        return ok


def _parse_price(form):
    """Return rounded Decimal price when mode is paid, or None when free."""
    if form.mode.data != "paid":
        return None
    return Decimal(form.price_per_day.data.strip()).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def _parse_deposit(form):
    """Return rounded Decimal security deposit when positive, or None when empty or zero."""
    raw = (form.security_deposit.data or "").strip()
    if not raw:
        return None
    amount = Decimal(raw).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return amount if amount > 0 else None


def _parse_max_borrow_days(form):
    """Return integer day limit when owner selected limited duration, else None (no limit)."""
    if (form.borrow_limit_type.data or "unlimited") != "limited":
        return None
    return int(form.max_borrow_days.data.strip())


def _process_uploaded_photos(existing_count):
    """
    Validate and save uploaded photos up to MAX_ITEM_PHOTOS total.
    Returns (saved_filenames, error_messages). Cleans up saved files if any file fails.
    """
    raw_files = [
        f for f in request.files.getlist("photos") if f and (f.filename or "").strip()
    ]
    if not raw_files:
        return [], []

    if existing_count + len(raw_files) > MAX_ITEM_PHOTOS:
        remaining = max(0, MAX_ITEM_PHOTOS - existing_count)
        return [], [
            f"You can attach up to {MAX_ITEM_PHOTOS} photos total ({remaining} slot(s) remaining)."
        ]

    upload_folder = current_app.config["UPLOAD_FOLDER"]
    max_bytes = current_app.config.get("MAX_IMAGE_BYTES", 3 * 1024 * 1024)
    blob_token = current_app.config.get("BLOB_READ_WRITE_TOKEN", "")
    saved_names = []
    try:
        for file_storage in raw_files:
            saved_names.append(
                save_verified_image(
                    file_storage,
                    upload_folder,
                    max_bytes=max_bytes,
                    blob_token=blob_token,
                )
            )
    except ValueError as exc:
        for name in saved_names:
            delete_uploaded_file(upload_folder, name, blob_token=blob_token)
        return [], [str(exc)]

    return saved_names, []


_ALLOWED_DISTANCES = (1, 2, 5, 10, 25)


def _escape_like(text):
    """Escape SQL LIKE wildcard characters so user searches match literally."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@items_bp.route("/browse")
def browse():
    """Browse active items with keyword, category, mode, state, district, and distance filters."""
    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()
    if category not in ITEM_CATEGORIES:
        category = ""

    mode = (request.args.get("mode") or "").strip()
    if mode not in ("free", "paid"):
        mode = ""

    selected_state = (request.args.get("state") or "").strip()
    if not is_valid_state(selected_state):
        selected_state = ""

    selected_district = (request.args.get("district") or "").strip()
    if not selected_state or not is_valid_state_district(selected_state, selected_district):
        selected_district = ""

    raw_dist = (request.args.get("distance") or "").strip()
    distance_km = None
    if raw_dist.isdigit() and int(raw_dist) in _ALLOWED_DISTANCES:
        distance_km = int(raw_dist)

    page = request.args.get("page", 1, type=int) or 1
    if page < 1:
        page = 1

    # Determine reference coordinates from logged-in user's saved profile area if available.
    ref_lat = None
    ref_lng = None
    ref_label = None
    if (
        current_user.is_authenticated
        and current_user.latitude is not None
        and current_user.longitude is not None
    ):
        ref_lat = float(current_user.latitude)
        ref_lng = float(current_user.longitude)
        ref_label = current_user.public_location_label

    distance_notice = ""
    if distance_km is not None and (ref_lat is None or ref_lng is None):
        distance_notice = (
            "Save your approximate location in your profile to filter by distance in kilometres."
        )

    stmt = (
        db.select(Item)
        .join(Item.owner)
        .options(selectinload(Item.images))
        .where(Item.status == "active", User.is_suspended.is_(False))
    )

    if q:
        pattern = f"%{_escape_like(q)}%"
        stmt = stmt.where(
            db.or_(
                Item.title.ilike(pattern, escape="\\"),
                Item.description.ilike(pattern, escape="\\"),
                Item.area_label.ilike(pattern, escape="\\"),
                Item.district.ilike(pattern, escape="\\"),
                Item.state_ut.ilike(pattern, escape="\\"),
                Item.pincode.ilike(pattern, escape="\\"),
            )
        )
    if category:
        stmt = stmt.where(Item.category == category)
    if mode:
        stmt = stmt.where(Item.mode == mode)
    if selected_state:
        stmt = stmt.where(Item.state_ut == selected_state)
    if selected_district:
        stmt = stmt.where(Item.district == selected_district)

    # Apply SQL bounding box first when both distance filter and reference location exist.
    if distance_km is not None and ref_lat is not None and ref_lng is not None:
        min_lat, max_lat, min_lng, max_lng = bounding_box(ref_lat, ref_lng, distance_km)
        stmt = stmt.where(
            Item.latitude >= min_lat,
            Item.latitude <= max_lat,
            Item.longitude >= min_lng,
            Item.longitude <= max_lng,
        )

    stmt = stmt.order_by(Item.created_at.desc(), Item.id.desc())
    candidates = db.session.execute(stmt).scalars().all()

    results = []
    for item in candidates:
        item_dist = None
        if ref_lat is not None and ref_lng is not None:
            item_dist = haversine_km(ref_lat, ref_lng, item.latitude, item.longitude)
            if distance_km is not None and item_dist > distance_km:
                continue
        results.append((item, item_dist))

    if distance_km is not None and ref_lat is not None and ref_lng is not None:
        results.sort(key=lambda pair: (pair[1], -pair[0].id))

    page_obj = paginate_list(results, page=page, per_page=12)

    filter_args = {}
    if q:
        filter_args["q"] = q
    if category:
        filter_args["category"] = category
    if mode:
        filter_args["mode"] = mode
    if distance_km is not None:
        filter_args["distance"] = distance_km
    if selected_state:
        filter_args["state"] = selected_state
    if selected_district:
        filter_args["district"] = selected_district

    return render_template(
        "items/browse.html",
        page_obj=page_obj,
        categories=ITEM_CATEGORIES,
        distances=_ALLOWED_DISTANCES,
        states_list=get_india_states(),
        districts_map=get_state_districts_map(),
        q=q,
        selected_category=category,
        selected_mode=mode,
        selected_distance=distance_km,
        selected_state=selected_state,
        selected_district=selected_district,
        ref_label=ref_label,
        distance_notice=distance_notice,
        filter_args=filter_args,
        has_active_filters=bool(filter_args),
    )


@items_bp.route("/mine")
@login_required
def my_items():
    """Show the logged-in user's active and paused item listings."""
    user_items = (
        db.session.execute(
            db.select(Item)
            .where(Item.owner_id == current_user.id, Item.status != "removed")
            .order_by(Item.created_at.desc(), Item.id.desc())
        )
        .scalars()
        .all()
    )
    return render_template("items/mine.html", items=user_items)


@items_bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    """Create a new item listing with up to 4 verified photos."""
    form = ItemForm()

    if request.method == "GET":
        form.borrow_limit_type.data = "unlimited"
        if current_user.state_ut and is_valid_state(current_user.state_ut):
            form.state_ut.data = current_user.state_ut
            sync_district_choices(form)
            if current_user.district:
                form.district.data = current_user.district
        form.house_flat.data = current_user.house_flat or ""
        form.street.data = current_user.street or ""
        form.area_label.data = current_user.area_label or ""
        form.landmark.data = current_user.landmark or ""
        form.pincode.data = current_user.pincode or ""
        if current_user.latitude is not None and current_user.longitude is not None:
            form.latitude.data = f"{current_user.latitude:.6f}"
            form.longitude.data = f"{current_user.longitude:.6f}"

    photo_errors = []
    if request.method == "POST" and not user_has_phone(current_user):
        flash(
            "Add your mobile number before listing an item.",
            "warning",
        )
    elif form.validate_on_submit():
        saved_filenames, photo_errors = _process_uploaded_photos(existing_count=0)
        if not photo_errors:
            item_lat, item_lng, _estimated = resolve_or_estimate_coordinates(
                form.latitude.data,
                form.longitude.data,
                state_ut=form.state_ut.data,
                district=form.district.data,
                locality=form.area_label.data,
                pincode=form.pincode.data,
                street=form.street.data,
                allow_external=not bool(current_app.config.get("TESTING")),
                require_result=True,
            )
            item = Item(
                owner_id=current_user.id,
                title=form.title.data,
                description=form.description.data,
                category=form.category.data,
                condition=form.condition.data,
                mode=form.mode.data,
                price_per_day=_parse_price(form),
                security_deposit=_parse_deposit(form),
                max_borrow_days=_parse_max_borrow_days(form),
                state_ut=form.state_ut.data,
                district=form.district.data,
                house_flat=form.house_flat.data,
                street=form.street.data,
                area_label=form.area_label.data,
                landmark=form.landmark.data or None,
                pincode=form.pincode.data,
                latitude=item_lat,
                longitude=item_lng,
                status="active",
            )
            db.session.add(item)
            db.session.flush()

            for idx, filename in enumerate(saved_filenames):
                db.session.add(ItemImage(item_id=item.id, filename=filename, sort_order=idx))

            db.session.commit()
            flash("Item listed.", "success")
            return redirect(url_for("items.my_items"))

    status_code = 400 if request.method == "POST" else 200
    return (
        render_template(
            "items/form.html",
            form=form,
            item=None,
            photo_errors=photo_errors,
            districts_map=get_state_districts_map(),
            default_lat=DEFAULT_MAP_LAT,
            default_lng=DEFAULT_MAP_LNG,
            max_photos=MAX_ITEM_PHOTOS,
        ),
        status_code,
    )


_REPORT_REASONS = [
    ("Inaccurate description", "Inaccurate description"),
    ("Prohibited or unsafe item", "Prohibited or unsafe item"),
    ("Spam or duplicate listing", "Spam or duplicate listing"),
    ("Suspected scam or misleading price", "Suspected scam or misleading price"),
    ("Other", "Other"),
]


class ReportForm(FlaskForm):
    """Form for reporting an item listing for admin review."""

    reason = SelectField(
        "Reason",
        choices=_REPORT_REASONS,
        validators=[DataRequired(message="Choose a reason for reporting.")],
    )
    details = TextAreaField(
        "Additional details (optional)",
        filters=[_strip_text],
        validators=[
            Optional(),
            Length(max=500, message="Details must be 500 characters or fewer."),
        ],
    )


def _can_view_item(item):
    """Check whether current_user is allowed to view non-active or suspended listings."""
    is_owner_or_admin = current_user.is_authenticated and (
        current_user.id == item.owner_id or current_user.role == "admin"
    )
    if item.owner.is_suspended and not is_owner_or_admin:
        return False
    if item.status != "active" and not is_owner_or_admin:
        return False
    return True


@items_bp.route("/<int:item_id>")
def detail(item_id):
    """Show full item details, unavailable booking dates, owner info, and report link."""
    item = db.session.execute(
        db.select(Item)
        .options(selectinload(Item.images), selectinload(Item.owner))
        .where(Item.id == item_id)
    ).scalar_one_or_none()
    if item is None or not _can_view_item(item):
        abort(404)

    distance_km = None
    if (
        current_user.is_authenticated
        and current_user.latitude is not None
        and current_user.longitude is not None
    ):
        distance_km = haversine_km(
            current_user.latitude, current_user.longitude, item.latitude, item.longitude
        )

    today_ist = datetime.now(timezone.utc).astimezone(get_ist_timezone()).date()
    unavailable_bookings = (
        db.session.execute(
            db.select(BorrowRequest)
            .where(
                BorrowRequest.item_id == item.id,
                BorrowRequest.status.in_(("approved", "handed_over")),
                BorrowRequest.end_date >= today_ist,
            )
            .order_by(BorrowRequest.start_date.asc())
        )
        .scalars()
        .all()
    )

    is_owner = current_user.is_authenticated and current_user.id == item.owner_id
    request_form = None
    if current_user.is_authenticated and not is_owner:
        request_form = BorrowRequestForm(max_borrow_days=item.max_borrow_days)
        if current_user.state_ut and is_valid_state(current_user.state_ut):
            request_form.state_ut.data = current_user.state_ut
            sync_district_choices(request_form)
            if current_user.district:
                request_form.district.data = current_user.district
        request_form.house_flat.data = current_user.house_flat or ""
        request_form.street.data = current_user.street or ""
        request_form.area_locality.data = current_user.area_label or ""
        request_form.landmark.data = current_user.landmark or ""
        request_form.pincode.data = current_user.pincode or ""
        if current_user.latitude is not None and current_user.longitude is not None:
            request_form.latitude.data = f"{current_user.latitude:.6f}"
            request_form.longitude.data = f"{current_user.longitude:.6f}"

    owner_trust = compute_trust_summary(item.owner_id)
    return render_template(
        "items/detail.html",
        item=item,
        distance_km=distance_km,
        unavailable_bookings=unavailable_bookings,
        is_owner=is_owner,
        request_form=request_form,
        owner_trust=owner_trust,
        districts_map=get_state_districts_map(),
        default_lat=DEFAULT_MAP_LAT,
        default_lng=DEFAULT_MAP_LNG,
    )


@items_bp.route("/<int:item_id>/report", methods=["GET", "POST"])
@login_required
def report_item(item_id):
    """Submit a report against an item listing for admin review."""
    item = db.session.execute(
        db.select(Item).options(selectinload(Item.owner)).where(Item.id == item_id)
    ).scalar_one_or_none()
    if item is None or item.status == "removed" or item.owner.is_suspended:
        abort(404)

    if item.owner_id == current_user.id:
        flash("You cannot report your own listing.", "warning")
        return redirect(url_for("items.detail", item_id=item.id))

    existing_open = db.session.execute(
        db.select(Report.id).where(
            Report.reporter_id == current_user.id,
            Report.item_id == item.id,
            Report.status == "open",
        )
    ).scalar_one_or_none()
    if existing_open is not None:
        flash("You already have an open report for this item.", "info")
        return redirect(url_for("items.detail", item_id=item.id))

    form = ReportForm()
    if form.validate_on_submit():
        report = Report(
            reporter_id=current_user.id,
            reported_user_id=item.owner_id,
            item_id=item.id,
            reason=form.reason.data,
            details=form.details.data or None,
            status="open",
        )
        db.session.add(report)
        db.session.commit()
        flash("Report submitted. An admin will review it.", "success")
        return redirect(url_for("items.detail", item_id=item.id))

    status_code = 400 if request.method == "POST" else 200
    return render_template("items/report.html", item=item, form=form), status_code


@items_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit(item_id):
    """Edit an existing non-removed item (owner or admin only)."""
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    _check_item_owner_or_admin(item)

    if item.status == "removed":
        flash("Removed items cannot be edited.", "warning")
        return redirect(url_for("items.my_items"))

    form = ItemForm()
    if request.method == "GET":
        form.title.data = item.title
        form.description.data = item.description
        form.category.data = item.category
        form.condition.data = item.condition
        form.mode.data = item.mode
        form.price_per_day.data = _format_decimal_input(item.price_per_day)
        form.security_deposit.data = _format_decimal_input(item.security_deposit)
        if item.max_borrow_days is not None:
            form.borrow_limit_type.data = "limited"
            form.max_borrow_days.data = str(item.max_borrow_days)
        else:
            form.borrow_limit_type.data = "unlimited"
            form.max_borrow_days.data = ""
        form.state_ut.data = item.state_ut or ""
        sync_district_choices(form)
        form.district.data = item.district or ""
        form.house_flat.data = item.house_flat or ""
        form.street.data = item.street or ""
        form.area_label.data = item.area_label
        form.landmark.data = item.landmark or ""
        form.pincode.data = item.pincode or ""
        form.latitude.data = f"{item.latitude:.6f}"
        form.longitude.data = f"{item.longitude:.6f}"

    photo_errors = []
    if request.method == "POST" and not user_has_phone(current_user):
        flash(
            "Add your mobile number before listing an item.",
            "warning",
        )
    elif form.validate_on_submit():
        existing_count = len(item.images)
        saved_filenames, photo_errors = _process_uploaded_photos(existing_count=existing_count)
        if not photo_errors:
            item_lat, item_lng, _estimated = resolve_or_estimate_coordinates(
                form.latitude.data,
                form.longitude.data,
                state_ut=form.state_ut.data,
                district=form.district.data,
                locality=form.area_label.data,
                pincode=form.pincode.data,
                street=form.street.data,
                allow_external=not bool(current_app.config.get("TESTING")),
                require_result=True,
            )
            item.title = form.title.data
            item.description = form.description.data
            item.category = form.category.data
            item.condition = form.condition.data
            item.mode = form.mode.data
            item.price_per_day = _parse_price(form)
            item.security_deposit = _parse_deposit(form)
            item.max_borrow_days = _parse_max_borrow_days(form)
            item.state_ut = form.state_ut.data
            item.district = form.district.data
            item.house_flat = form.house_flat.data
            item.street = form.street.data
            item.area_label = form.area_label.data
            item.landmark = form.landmark.data or None
            item.pincode = form.pincode.data
            item.latitude = item_lat
            item.longitude = item_lng

            next_order = (
                max((img.sort_order for img in item.images), default=-1) + 1
            )
            for offset, filename in enumerate(saved_filenames):
                db.session.add(
                    ItemImage(
                        item_id=item.id,
                        filename=filename,
                        sort_order=next_order + offset,
                    )
                )

            db.session.commit()
            flash("Item updated.", "success")
            return redirect(url_for("items.my_items"))

    status_code = 400 if request.method == "POST" else 200
    return (
        render_template(
            "items/form.html",
            form=form,
            item=item,
            photo_errors=photo_errors,
            districts_map=get_state_districts_map(),
            default_lat=DEFAULT_MAP_LAT,
            default_lng=DEFAULT_MAP_LNG,
            max_photos=MAX_ITEM_PHOTOS,
        ),
        status_code,
    )


@items_bp.route("/<int:item_id>/toggle-status", methods=["POST"])
@login_required
def toggle_status(item_id):
    """Pause an active listing or re-activate a paused listing."""
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    _check_item_owner_or_admin(item)

    if item.status == "removed":
        flash("Removed items cannot be paused or resumed here.", "warning")
        return redirect(url_for("items.my_items"))

    if item.status == "active":
        item.status = "paused"
        flash("Item paused. It is hidden from browse until you resume it.", "info")
    else:
        item.status = "active"
        flash("Item is active again.", "success")

    db.session.commit()
    return redirect(url_for("items.my_items"))


@items_bp.route("/<int:item_id>/remove", methods=["POST"])
@login_required
def remove(item_id):
    """Soft-delete an item by setting status='removed' (keeps borrow history intact)."""
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    _check_item_owner_or_admin(item)

    if item.status != "removed":
        item.status = "removed"
        db.session.commit()
        flash("Item removed.", "info")

    return redirect(url_for("items.my_items"))


@items_bp.route("/<int:item_id>/images/<int:image_id>/delete", methods=["POST"])
@login_required
def delete_image(item_id, image_id):
    """Remove a single photo from an item listing (owner or admin only)."""
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)
    _check_item_owner_or_admin(item)

    image = db.session.get(ItemImage, image_id)
    if image is None or image.item_id != item.id:
        abort(404)

    filename = image.filename
    db.session.delete(image)
    db.session.commit()
    delete_uploaded_file(
        current_app.config["UPLOAD_FOLDER"],
        filename,
        blob_token=current_app.config.get("BLOB_READ_WRITE_TOKEN", ""),
    )

    flash("Photo removed.", "info")
    return redirect(url_for("items.edit", item_id=item.id))
