"""
Borrow requests and in-app notifications blueprint for SWAPSPACE.
"""

from datetime import datetime, timezone

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from sqlalchemy.orm import selectinload
from wtforms import DateField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

from extensions import db
from india_locations import (
    get_state_districts_map,
    resolve_or_estimate_coordinates,
    state_select_choices,
    sync_district_choices,
    validate_indian_address_form,
)
from models import BorrowRequest, Item, Notification, PushSubscription, Review, utc_now
from push_service import is_push_configured
from routes.reviews import compute_trust_summary
from utils import (
    DEFAULT_MAP_LAT,
    DEFAULT_MAP_LNG,
    get_ist_timezone,
    haversine_km,
    user_has_phone,
)

borrow_bp = Blueprint("borrow", __name__, url_prefix="/borrow")


def _today_ist():
    """Return the current calendar date in Asia/Kolkata (IST)."""
    return datetime.now(timezone.utc).astimezone(get_ist_timezone()).date()


def _strip_text(value):
    return value.strip() if isinstance(value, str) else value


def _dates_overlap(item_id, start_date, end_date, exclude_request_id=None):
    """Return True if [start_date, end_date] overlaps an approved or handed-over booking."""
    stmt = db.select(BorrowRequest.id).where(
        BorrowRequest.item_id == item_id,
        BorrowRequest.status.in_(("approved", "handed_over")),
        BorrowRequest.start_date <= end_date,
        BorrowRequest.end_date >= start_date,
    )
    if exclude_request_id is not None:
        stmt = stmt.where(BorrowRequest.id != exclude_request_id)
    overlap_id = db.session.execute(stmt).scalar_one_or_none()
    return overlap_id is not None


class BorrowRequestForm(FlaskForm):
    """Form for submitting a borrow request on an active item."""

    def __init__(self, max_borrow_days=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.max_borrow_days = max_borrow_days
        self.state_ut.choices = state_select_choices()
        sync_district_choices(self)

    start_date = DateField(
        "Start date",
        format="%Y-%m-%d",
        validators=[DataRequired(message="Choose a start date.")],
    )
    end_date = DateField(
        "End date",
        format="%Y-%m-%d",
        validators=[DataRequired(message="Choose an end date.")],
    )
    state_ut = SelectField("State / UT", choices=[], validate_choice=False)
    district = SelectField("District", choices=[], validate_choice=False)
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
    area_locality = StringField(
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
    message = TextAreaField(
        "Message to owner (optional)",
        filters=[_strip_text],
        validators=[
            Optional(),
            Length(max=300, message="Message must be 300 characters or fewer."),
        ],
    )

    def validate(self, extra_validators=None):
        sync_district_choices(self)
        ok = super().validate(extra_validators=extra_validators)
        if not validate_indian_address_form(
            self, area_field_name="area_locality", required=True
        ):
            ok = False

        today = _today_ist()
        if self.start_date.data and self.start_date.data < today:
            self.start_date.errors.append("Start date cannot be in the past.")
            ok = False
        if self.start_date.data and self.end_date.data:
            if self.end_date.data < self.start_date.data:
                self.end_date.errors.append("End date cannot be before the start date.")
                ok = False
            elif self.max_borrow_days is not None:
                duration_days = (self.end_date.data - self.start_date.data).days + 1
                if duration_days > self.max_borrow_days:
                    day_word = "day" if self.max_borrow_days == 1 else "days"
                    self.end_date.errors.append(
                        f"Owner allows borrowing this item for at most {self.max_borrow_days} {day_word}."
                    )
                    ok = False
        return ok


def _create_notification(user_id, message, link_url=None):
    """Insert an in-app notification row inside the current transaction."""
    db.session.add(
        Notification(
            user_id=user_id,
            message=message[:300],
            link_url=link_url,
        )
    )


def _is_overdue(borrow_req, today=None):
    """Return True if an active approved/handed-over borrow has passed its end_date."""
    if today is None:
        today = _today_ist()
    return borrow_req.status in ("approved", "handed_over") and borrow_req.end_date < today


def _request_steps(borrow_req):
    """Build step progression data for a borrow request."""
    if borrow_req.status in ("rejected", "cancelled"):
        return []
    steps = [
        ("pending", "Requested"),
        ("approved", "Approved"),
        ("handed_over", "Handed over"),
        ("returned", "Returned"),
    ]
    order = {"pending": 0, "approved": 1, "handed_over": 2, "returned": 3}
    current_idx = order.get(borrow_req.status, 0)
    return [
        {
            "key": key,
            "label": label,
            "state": "done" if idx < current_idx else ("current" if idx == current_idx else "upcoming"),
        }
        for idx, (key, label) in enumerate(steps)
    ]


@borrow_bp.route("/request/<int:item_id>", methods=["POST"])
@login_required
def create_request(item_id):
    """Validate and create a new borrow request for an active item."""
    item = db.session.execute(
        db.select(Item)
        .options(selectinload(Item.images), selectinload(Item.owner))
        .where(Item.id == item_id)
    ).scalar_one_or_none()
    if item is None or item.status != "active" or item.owner.is_suspended:
        abort(404)

    if item.owner_id == current_user.id:
        abort(403)

    form = BorrowRequestForm(max_borrow_days=item.max_borrow_days)
    if not user_has_phone(current_user):
        flash(
            "Add your mobile number before sending a borrow request.",
            "warning",
        )
    else:
        existing_pending = db.session.execute(
            db.select(BorrowRequest.id).where(
                BorrowRequest.item_id == item.id,
                BorrowRequest.borrower_id == current_user.id,
                BorrowRequest.status == "pending",
            )
        ).scalar_one_or_none()

        if existing_pending is not None:
            flash("You already have a pending request for this item.", "warning")
            return redirect(url_for("borrow.request_detail", request_id=existing_pending))

        if form.validate_on_submit():
            if _dates_overlap(item.id, form.start_date.data, form.end_date.data):
                form.start_date.errors.append(
                    "Those dates overlap with an approved booking. Check unavailable dates."
                )
            else:
                req_lat, req_lng, _estimated = resolve_or_estimate_coordinates(
                    form.latitude.data,
                    form.longitude.data,
                    state_ut=form.state_ut.data,
                    district=form.district.data,
                    locality=form.area_locality.data,
                    pincode=form.pincode.data,
                    street=form.street.data,
                    allow_external=not bool(current_app.config.get("TESTING")),
                    require_result=True,
                )
                req = BorrowRequest(
                    item_id=item.id,
                    borrower_id=current_user.id,
                    start_date=form.start_date.data,
                    end_date=form.end_date.data,
                    message=form.message.data or None,
                    state_ut=form.state_ut.data,
                    district=form.district.data,
                    house_flat=form.house_flat.data,
                    street=form.street.data,
                    area_locality=form.area_locality.data,
                    landmark=form.landmark.data or None,
                    pincode=form.pincode.data,
                    latitude=req_lat,
                    longitude=req_lng,
                    status="pending",
                )
                db.session.add(req)
                db.session.flush()
                _create_notification(
                    user_id=item.owner_id,
                    message=f"{current_user.name} requested '{item.title}'.",
                    link_url=url_for("borrow.request_detail", request_id=req.id),
                )
                db.session.commit()
                flash("Request sent. The owner will see it in their incoming requests.", "success")
                return redirect(url_for("borrow.request_detail", request_id=req.id))

    distance_km = None
    if current_user.latitude is not None and current_user.longitude is not None:
        distance_km = haversine_km(
            current_user.latitude, current_user.longitude, item.latitude, item.longitude
        )
    today_ist = _today_ist()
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
    return (
        render_template(
            "items/detail.html",
            item=item,
            distance_km=distance_km,
            unavailable_bookings=unavailable_bookings,
            is_owner=False,
            request_form=form,
            owner_trust=compute_trust_summary(item.owner_id),
            districts_map=get_state_districts_map(),
            default_lat=DEFAULT_MAP_LAT,
            default_lng=DEFAULT_MAP_LNG,
        ),
        400,
    )


@borrow_bp.route("/my-requests")
@login_required
def my_requests():
    """List outgoing borrow requests made by the current user."""
    reqs = (
        db.session.execute(
            db.select(BorrowRequest)
            .options(selectinload(BorrowRequest.item).selectinload(Item.owner))
            .where(BorrowRequest.borrower_id == current_user.id)
            .order_by(BorrowRequest.created_at.desc(), BorrowRequest.id.desc())
        )
        .scalars()
        .all()
    )
    today = _today_ist()
    overdue_ids = {r.id for r in reqs if _is_overdue(r, today)}
    return render_template("borrow/my_requests.html", requests_list=reqs, overdue_ids=overdue_ids)


@borrow_bp.route("/incoming")
@login_required
def incoming_requests():
    """List incoming borrow requests for items owned by the current user."""
    reqs = (
        db.session.execute(
            db.select(BorrowRequest)
            .join(BorrowRequest.item)
            .options(selectinload(BorrowRequest.item), selectinload(BorrowRequest.borrower))
            .where(Item.owner_id == current_user.id)
            .order_by(BorrowRequest.created_at.desc(), BorrowRequest.id.desc())
        )
        .scalars()
        .all()
    )
    today = _today_ist()
    overdue_ids = {r.id for r in reqs if _is_overdue(r, today)}
    return render_template("borrow/incoming.html", requests_list=reqs, overdue_ids=overdue_ids)


@borrow_bp.route("/requests/<int:request_id>")
@login_required
def request_detail(request_id):
    """Show full timeline and status of a borrow request to borrower, owner, or admin."""
    req = db.session.execute(
        db.select(BorrowRequest)
        .options(
            selectinload(BorrowRequest.item).selectinload(Item.owner),
            selectinload(BorrowRequest.borrower),
        )
        .where(BorrowRequest.id == request_id)
    ).scalar_one_or_none()
    if req is None:
        abort(404)

    is_borrower = req.borrower_id == current_user.id
    is_owner = req.item.owner_id == current_user.id
    is_admin = current_user.role == "admin"
    if not (is_borrower or is_owner or is_admin):
        abort(403)

    show_phones = req.status in ("approved", "handed_over", "returned")
    reviews_list = []
    user_has_reviewed = False
    if req.status == "returned":
        reviews_list = (
            db.session.execute(
                db.select(Review)
                .options(selectinload(Review.reviewer))
                .where(Review.request_id == req.id)
                .order_by(Review.created_at.asc())
            )
            .scalars()
            .all()
        )
        user_has_reviewed = any(r.reviewer_id == current_user.id for r in reviews_list)

    return render_template(
        "borrow/detail.html",
        req=req,
        is_borrower=is_borrower,
        is_owner=is_owner,
        show_phones=show_phones,
        is_overdue=_is_overdue(req),
        steps=_request_steps(req),
        reviews_list=reviews_list,
        user_has_reviewed=user_has_reviewed,
    )


def _clean_reason():
    """Read optional owner decision reason up to 300 characters."""
    raw = (request.form.get("decision_reason") or "").strip()
    return raw[:300] if raw else None


@borrow_bp.route("/requests/<int:request_id>/approve", methods=["POST"])
@login_required
def approve_request(request_id):
    """Approve a pending request after re-checking date overlaps (owner or admin only)."""
    req = db.session.execute(
        db.select(BorrowRequest)
        .options(selectinload(BorrowRequest.item), selectinload(BorrowRequest.borrower))
        .where(BorrowRequest.id == request_id)
    ).scalar_one_or_none()
    if req is None:
        abort(404)

    if req.item.owner_id != current_user.id and current_user.role != "admin":
        abort(403)

    if req.status != "pending":
        flash("Only pending requests can be approved.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    if req.borrower.is_suspended:
        flash("Cannot approve: the borrower account is suspended.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    if req.item.status != "active":
        flash("This item is paused or removed and cannot accept approvals.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    if _dates_overlap(req.item_id, req.start_date, req.end_date, exclude_request_id=req.id):
        flash(
            "Cannot approve: these dates now overlap with another approved booking.",
            "danger",
        )
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    req.status = "approved"
    req.decision_reason = _clean_reason()
    req.decided_at = utc_now()

    _create_notification(
        user_id=req.borrower_id,
        message=f"Your request for '{req.item.title}' was approved.",
        link_url=url_for("borrow.request_detail", request_id=req.id),
    )
    db.session.commit()
    flash("Request approved. Phone numbers are now visible to both parties.", "success")
    return redirect(url_for("borrow.request_detail", request_id=req.id))


@borrow_bp.route("/requests/<int:request_id>/reject", methods=["POST"])
@login_required
def reject_request(request_id):
    """Reject a pending request with an optional reason (owner or admin only)."""
    req = db.session.execute(
        db.select(BorrowRequest)
        .options(selectinload(BorrowRequest.item))
        .where(BorrowRequest.id == request_id)
    ).scalar_one_or_none()
    if req is None:
        abort(404)

    if req.item.owner_id != current_user.id and current_user.role != "admin":
        abort(403)

    if req.status != "pending":
        flash("Only pending requests can be rejected.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    req.status = "rejected"
    req.decision_reason = _clean_reason()
    req.decided_at = utc_now()

    _create_notification(
        user_id=req.borrower_id,
        message=f"Your request for '{req.item.title}' was rejected.",
        link_url=url_for("borrow.request_detail", request_id=req.id),
    )
    db.session.commit()
    flash("Request rejected.", "info")
    return redirect(url_for("borrow.incoming_requests"))


@borrow_bp.route("/requests/<int:request_id>/handover", methods=["POST"])
@login_required
def mark_handed_over(request_id):
    """Mark an approved borrow request as handed over (owner or admin only)."""
    req = db.session.execute(
        db.select(BorrowRequest)
        .options(selectinload(BorrowRequest.item))
        .where(BorrowRequest.id == request_id)
    ).scalar_one_or_none()
    if req is None:
        abort(404)

    if req.item.owner_id != current_user.id and current_user.role != "admin":
        abort(403)

    if req.status != "approved":
        flash("Only approved requests can be marked as handed over.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    req.status = "handed_over"
    req.handed_over_at = utc_now()
    _create_notification(
        user_id=req.borrower_id,
        message=f"'{req.item.title}' has been marked as handed over.",
        link_url=url_for("borrow.request_detail", request_id=req.id),
    )
    db.session.commit()
    flash("Item marked as handed over.", "success")
    return redirect(url_for("borrow.request_detail", request_id=req.id))


@borrow_bp.route("/requests/<int:request_id>/return", methods=["POST"])
@login_required
def mark_returned(request_id):
    """Mark a handed-over borrow request as returned (owner or admin only)."""
    req = db.session.execute(
        db.select(BorrowRequest)
        .options(selectinload(BorrowRequest.item))
        .where(BorrowRequest.id == request_id)
    ).scalar_one_or_none()
    if req is None:
        abort(404)

    if req.item.owner_id != current_user.id and current_user.role != "admin":
        abort(403)

    if req.status != "handed_over":
        flash("Mark the item as handed over before marking it returned.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    req.status = "returned"
    req.returned_at = utc_now()
    _create_notification(
        user_id=req.borrower_id,
        message=f"'{req.item.title}' has been marked as returned. You can leave a review.",
        link_url=url_for("borrow.request_detail", request_id=req.id),
    )
    db.session.commit()
    flash("Item marked as returned. Exchange complete.", "success")
    return redirect(url_for("borrow.request_detail", request_id=req.id))


@borrow_bp.route("/requests/<int:request_id>/cancel", methods=["POST"])
@login_required
def cancel_request(request_id):
    """Allow the borrower (or an admin) to cancel a pending request."""
    req = db.session.execute(
        db.select(BorrowRequest)
        .options(selectinload(BorrowRequest.item))
        .where(BorrowRequest.id == request_id)
    ).scalar_one_or_none()
    if req is None:
        abort(404)

    if req.borrower_id != current_user.id and current_user.role != "admin":
        abort(403)

    if req.status != "pending":
        flash("Only pending requests can be cancelled.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    req.status = "cancelled"
    _create_notification(
        user_id=req.item.owner_id,
        message=f"{current_user.name} cancelled their request for '{req.item.title}'.",
        link_url=url_for("borrow.request_detail", request_id=req.id),
    )
    db.session.commit()
    flash("Request cancelled.", "info")
    return redirect(url_for("borrow.my_requests"))


@borrow_bp.route("/notifications")
@login_required
def notifications():
    """List in-app notifications for the current user."""
    items_list = (
        db.session.execute(
            db.select(Notification)
            .where(Notification.user_id == current_user.id)
            .order_by(Notification.created_at.desc(), Notification.id.desc())
        )
        .scalars()
        .all()
    )
    device_count = (
        db.session.execute(
            db.select(db.func.count(PushSubscription.id)).where(
                PushSubscription.user_id == current_user.id
            )
        ).scalar_one()
        or 0
    )
    return render_template(
        "notifications/list.html",
        notifications=items_list,
        push_configured=is_push_configured(current_app.config),
        push_device_count=int(device_count),
    )


@borrow_bp.route("/notifications/subscribe", methods=["POST"])
@login_required
def subscribe_push():
    """Save or update a browser / Android push subscription for the logged-in user."""
    if not is_push_configured(current_app.config):
        return jsonify({"ok": False, "error": "Push notifications are not enabled on this server."}), 503

    payload = request.get_json(silent=True) or {}
    endpoint = (payload.get("endpoint") or "").strip()
    keys = payload.get("keys") if isinstance(payload.get("keys"), dict) else {}
    p256dh = (keys.get("p256dh") or "").strip()
    auth = (keys.get("auth") or "").strip()

    if not endpoint.startswith("https://") or len(endpoint) > 500:
        return jsonify({"ok": False, "error": "Invalid push endpoint."}), 400
    if not (10 <= len(p256dh) <= 255) or not (8 <= len(auth) <= 255):
        return jsonify({"ok": False, "error": "Invalid push encryption keys."}), 400

    ua = (request.user_agent.string or "").strip()[:200] or None
    existing = db.session.execute(
        db.select(PushSubscription).where(PushSubscription.endpoint == endpoint)
    ).scalar_one_or_none()
    if existing is not None:
        # Re-bind this device endpoint strictly to the active account on shared devices.
        existing.user_id = current_user.id
        existing.p256dh = p256dh
        existing.auth = auth
        existing.user_agent = ua
    else:
        db.session.add(
            PushSubscription(
                user_id=current_user.id,
                endpoint=endpoint,
                p256dh=p256dh,
                auth=auth,
                user_agent=ua,
            )
        )
    db.session.commit()

    device_count = (
        db.session.execute(
            db.select(db.func.count(PushSubscription.id)).where(
                PushSubscription.user_id == current_user.id
            )
        ).scalar_one()
        or 0
    )
    return jsonify({"ok": True, "subscription_count": int(device_count)}), 200


@borrow_bp.route("/notifications/unsubscribe", methods=["POST"])
@login_required
def unsubscribe_push():
    """Remove this device's push subscription (or all devices for the user)."""
    payload = request.get_json(silent=True) or {}
    endpoint = (payload.get("endpoint") or request.form.get("endpoint") or "").strip()
    remove_all = bool(payload.get("all"))

    if remove_all:
        subs = (
            db.session.execute(
                db.select(PushSubscription).where(PushSubscription.user_id == current_user.id)
            )
            .scalars()
            .all()
        )
        for sub in subs:
            db.session.delete(sub)
        db.session.commit()
    elif endpoint:
        sub = db.session.execute(
            db.select(PushSubscription).where(PushSubscription.endpoint == endpoint)
        ).scalar_one_or_none()
        if sub is not None:
            if sub.user_id != current_user.id and current_user.role != "admin":
                abort(403)
            db.session.delete(sub)
            db.session.commit()

    device_count = (
        db.session.execute(
            db.select(db.func.count(PushSubscription.id)).where(
                PushSubscription.user_id == current_user.id
            )
        ).scalar_one()
        or 0
    )
    return jsonify({"ok": True, "subscription_count": int(device_count)}), 200


@borrow_bp.route("/notifications/test", methods=["POST"])
@login_required
def send_test_notification():
    """Send a test in-app and Web Push alert to the current user's subscribed devices."""
    device_count = (
        db.session.execute(
            db.select(db.func.count(PushSubscription.id)).where(
                PushSubscription.user_id == current_user.id
            )
        ).scalar_one()
        or 0
    )
    if device_count == 0:
        flash("Enable phone notifications on this device first before testing.", "warning")
        return redirect(url_for("borrow.notifications"))

    db.session.add(
        Notification(
            user_id=current_user.id,
            message="Test notification from SWAPSPACE. Alerts on this device are active.",
            link_url=url_for("borrow.notifications"),
        )
    )
    db.session.commit()
    flash(f"Test alert sent to {device_count} linked device(s).", "success")
    return redirect(url_for("borrow.notifications"))


@borrow_bp.route("/notifications/<int:notif_id>/read", methods=["POST"])
@login_required
def mark_notification_read(notif_id):
    """Mark one notification as read and follow its internal link if requested."""
    notif = db.session.get(Notification, notif_id)
    if notif is None:
        abort(404)
    if notif.user_id != current_user.id and current_user.role != "admin":
        abort(403)

    if not notif.is_read:
        notif.is_read = True
        db.session.commit()

    go_to_link = request.form.get("open") == "1"
    if go_to_link and notif.link_url and notif.link_url.startswith("/") and not notif.link_url.startswith("//"):
        return redirect(notif.link_url)

    flash("Notification marked as read.", "info")
    return redirect(url_for("borrow.notifications"))


@borrow_bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_notifications_read():
    """Mark all unread notifications for the current user as read."""
    unread = (
        db.session.execute(
            db.select(Notification).where(
                Notification.user_id == current_user.id,
                Notification.is_read.is_(False),
            )
        )
        .scalars()
        .all()
    )
    for notif in unread:
        notif.is_read = True
    db.session.commit()
    flash("All notifications marked as read.", "info")
    return redirect(url_for("borrow.notifications"))
