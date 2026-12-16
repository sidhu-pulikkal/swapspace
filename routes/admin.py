"""
Admin moderation blueprint for SWAPSPACE.

All routes require an authenticated admin user (role == 'admin') and return
HTTP 403 otherwise. Every moderation change writes an AdminAction audit row.
"""

from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.orm import selectinload

from extensions import db
from models import AdminAction, BorrowRequest, Item, Notification, PushSubscription, Report, SUPPORT_CATEGORIES, SupportMessage, User, utc_now
from push_service import is_push_configured, sanitize_internal_link, send_admin_broadcast
from routes.support import SUPPORT_CATEGORY_LABELS

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view_func):
    """Ensure the caller is signed in and has role == 'admin' (HTTP 403 otherwise)."""
    @wraps(view_func)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin":
            abort(403)
        return view_func(*args, **kwargs)

    return wrapped


def _log_admin_action(action_type, target_type, target_id, note=None):
    """Record a permanent AdminAction audit entry in the active DB transaction."""
    clean_note = (note or "").strip()[:300] or None
    db.session.add(
        AdminAction(
            admin_id=current_user.id,
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            note=clean_note,
        )
    )


def _escape_like(text):
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


@admin_bp.route("/")
@admin_required
def dashboard():
    """Admin overview with real counts and latest audit log entries."""
    counts = {
        "total_users": db.session.execute(db.select(db.func.count(User.id))).scalar_one() or 0,
        "suspended_users": db.session.execute(
            db.select(db.func.count(User.id)).where(User.is_suspended.is_(True))
        ).scalar_one()
        or 0,
        "active_items": db.session.execute(
            db.select(db.func.count(Item.id)).where(Item.status == "active")
        ).scalar_one()
        or 0,
        "open_reports": db.session.execute(
            db.select(db.func.count(Report.id)).where(Report.status == "open")
        ).scalar_one()
        or 0,
        "open_support": db.session.execute(
            db.select(db.func.count(SupportMessage.id)).where(SupportMessage.status == "open")
        ).scalar_one()
        or 0,
        "borrow_requests": db.session.execute(
            db.select(db.func.count(BorrowRequest.id))
        ).scalar_one()
        or 0,
    }
    recent_actions = (
        db.session.execute(
            db.select(AdminAction)
            .options(selectinload(AdminAction.admin))
            .order_by(AdminAction.created_at.desc(), AdminAction.id.desc())
            .limit(10)
        )
        .scalars()
        .all()
    )
    return render_template("admin/dashboard.html", counts=counts, recent_actions=recent_actions)


@admin_bp.route("/users")
@admin_required
def users():
    """List and filter user accounts for suspension moderation."""
    status_filter = (request.args.get("status") or "all").strip()
    q = (request.args.get("q") or "").strip()

    stmt = db.select(User)
    if status_filter == "active":
        stmt = stmt.where(User.is_suspended.is_(False))
    elif status_filter == "suspended":
        stmt = stmt.where(User.is_suspended.is_(True))
    else:
        status_filter = "all"

    if q:
        pattern = f"%{_escape_like(q)}%"
        stmt = stmt.where(
            db.or_(
                User.name.ilike(pattern, escape="\\"),
                User.email.ilike(pattern, escape="\\"),
            )
        )

    stmt = stmt.order_by(User.created_at.desc(), User.id.desc())
    users_list = db.session.execute(stmt).scalars().all()
    return render_template(
        "admin/users.html",
        users_list=users_list,
        status_filter=status_filter,
        q=q,
    )


@admin_bp.route("/users/<int:user_id>/toggle-suspend", methods=["POST"])
@admin_required
def toggle_suspend_user(user_id):
    """Suspend or unsuspend a user account and record an audit log entry."""
    target = db.session.get(User, user_id)
    if target is None:
        abort(404)

    if target.id == current_user.id:
        flash("You cannot suspend your own admin account.", "warning")
        return redirect(url_for("admin.users"))

    note = request.form.get("note")
    if target.is_suspended:
        target.is_suspended = False
        _log_admin_action("unsuspend_user", "user", target.id, note)
        flash(f"User {target.name} has been unsuspended.", "success")
    else:
        target.is_suspended = True
        _log_admin_action("suspend_user", "user", target.id, note)
        flash(f"User {target.name} has been suspended.", "info")

    db.session.commit()
    return redirect(url_for("admin.users"))


@admin_bp.route("/items")
@admin_required
def items():
    """List and filter all item listings across active, paused, and removed statuses."""
    status_filter = (request.args.get("status") or "all").strip()
    q = (request.args.get("q") or "").strip()

    stmt = db.select(Item).options(selectinload(Item.owner))
    if status_filter in ("active", "paused", "removed"):
        stmt = stmt.where(Item.status == status_filter)
    else:
        status_filter = "all"

    if q:
        pattern = f"%{_escape_like(q)}%"
        stmt = stmt.where(
            db.or_(
                Item.title.ilike(pattern, escape="\\"),
                Item.area_label.ilike(pattern, escape="\\"),
            )
        )

    stmt = stmt.order_by(Item.created_at.desc(), Item.id.desc())
    items_list = db.session.execute(stmt).scalars().all()
    return render_template(
        "admin/items.html",
        items_list=items_list,
        status_filter=status_filter,
        q=q,
    )


@admin_bp.route("/items/<int:item_id>/remove", methods=["POST"])
@admin_required
def remove_item(item_id):
    """Soft-remove an item listing as an admin and log the action."""
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)

    if item.status != "removed":
        note = request.form.get("note")
        item.status = "removed"
        _log_admin_action("remove_item", "item", item.id, note)
        db.session.add(
            Notification(
                user_id=item.owner_id,
                message=f"An admin removed your listing '{item.title}'.",
                link_url=url_for("items.my_items"),
            )
        )
        db.session.commit()
        flash("Item marked as removed.", "info")

    return redirect(url_for("admin.items"))


@admin_bp.route("/items/<int:item_id>/restore", methods=["POST"])
@admin_required
def restore_item(item_id):
    """Restore a removed or paused item listing back to active status."""
    item = db.session.get(Item, item_id)
    if item is None:
        abort(404)

    if item.status != "active":
        note = request.form.get("note")
        item.status = "active"
        _log_admin_action("restore_item", "item", item.id, note)
        db.session.add(
            Notification(
                user_id=item.owner_id,
                message=f"An admin restored your listing '{item.title}'.",
                link_url=url_for("items.detail", item_id=item.id),
            )
        )
        db.session.commit()
        flash("Item restored to active.", "success")

    return redirect(url_for("admin.items"))


@admin_bp.route("/reports")
@admin_required
def reports():
    """View and filter user-submitted item reports."""
    status_filter = (request.args.get("status") or "open").strip()
    stmt = db.select(Report).options(
        selectinload(Report.reporter),
        selectinload(Report.reported_user),
        selectinload(Report.item),
        selectinload(Report.resolved_by),
    )
    if status_filter in ("open", "resolved", "dismissed"):
        stmt = stmt.where(Report.status == status_filter)
    else:
        status_filter = "all"

    stmt = stmt.order_by(Report.created_at.desc(), Report.id.desc())
    reports_list = db.session.execute(stmt).scalars().all()
    return render_template(
        "admin/reports.html",
        reports_list=reports_list,
        status_filter=status_filter,
    )


def _close_report(report_id, new_status, action_type):
    report = db.session.get(Report, report_id)
    if report is None:
        abort(404)
    if report.status != "open":
        flash("This report has already been handled.", "info")
        return redirect(url_for("admin.reports"))

    note = (request.form.get("resolution_note") or "").strip()[:300] or None
    report.status = new_status
    report.resolution_note = note
    report.resolved_by_id = current_user.id
    report.resolved_at = utc_now()
    _log_admin_action(action_type, "report", report.id, note)
    db.session.commit()
    flash(f"Report #{report.id} marked as {new_status}.", "success")
    return redirect(url_for("admin.reports"))


@admin_bp.route("/reports/<int:report_id>/resolve", methods=["POST"])
@admin_required
def resolve_report(report_id):
    """Uphold/resolve an open report (affects reported user's Trust Score)."""
    return _close_report(report_id, "resolved", "resolve_report")


@admin_bp.route("/reports/<int:report_id>/dismiss", methods=["POST"])
@admin_required
def dismiss_report(report_id):
    """Dismiss an open report without Trust Score penalty."""
    return _close_report(report_id, "dismissed", "dismiss_report")


@admin_bp.route("/support")
@admin_required
def support():
    """View and filter customer questions and complaints sent via Support."""
    status_filter = (request.args.get("status") or "open").strip()
    category_filter = (request.args.get("category") or "all").strip()

    stmt = db.select(SupportMessage).options(
        selectinload(SupportMessage.user),
        selectinload(SupportMessage.replied_by),
    )
    if status_filter in ("open", "answered"):
        stmt = stmt.where(SupportMessage.status == status_filter)
    else:
        status_filter = "all"

    if category_filter in SUPPORT_CATEGORIES:
        stmt = stmt.where(SupportMessage.category == category_filter)
    else:
        category_filter = "all"

    stmt = stmt.order_by(SupportMessage.created_at.desc(), SupportMessage.id.desc())
    tickets = db.session.execute(stmt).scalars().all()
    return render_template(
        "admin/support.html",
        tickets=tickets,
        status_filter=status_filter,
        category_filter=category_filter,
        category_labels=SUPPORT_CATEGORY_LABELS,
    )


@admin_bp.route("/support/<int:ticket_id>/reply", methods=["POST"])
@admin_required
def reply_support(ticket_id):
    """Save an admin response to a support ticket and alert the user in Alerts."""
    ticket = db.session.get(SupportMessage, ticket_id)
    if ticket is None:
        abort(404)

    return_status = (request.form.get("return_status") or "open").strip()
    if return_status not in ("open", "answered", "all"):
        return_status = "open"

    reply_text = (request.form.get("admin_reply") or "").strip()
    if len(reply_text) < 2 or len(reply_text) > 1500:
        flash("Admin response must be between 2 and 1,500 characters.", "danger")
        return redirect(url_for("admin.support", status=return_status))

    ticket.admin_reply = reply_text
    ticket.status = "answered"
    ticket.replied_by_id = current_user.id
    ticket.replied_at = utc_now()

    _log_admin_action("reply_support", "support_message", ticket.id, reply_text[:300])

    prefix = f"Support reply on '{ticket.subject[:80]}': "
    max_preview = max(20, 300 - len(prefix))
    preview = (
        reply_text
        if len(reply_text) <= max_preview
        else reply_text[: max_preview - 3].rstrip() + "..."
    )
    db.session.add(
        Notification(
            user_id=ticket.user_id,
            message=(prefix + preview)[:300],
            link_url=url_for("support.detail", ticket_id=ticket.id),
        )
    )
    db.session.commit()
    flash(f"Response sent to {ticket.user.name}. They can open it from Alerts.", "success")
    return redirect(url_for("admin.support", status=return_status))


@admin_bp.route("/broadcast", methods=["GET", "POST"])
@admin_required
def broadcast():
    """Send a manual announcement alert to active members and subscribed Android/web devices."""
    active_users_count = (
        db.session.execute(
            db.select(db.func.count(User.id)).where(User.is_suspended.is_(False))
        ).scalar_one()
        or 0
    )
    subscribed_devices_count = (
        db.session.execute(db.select(db.func.count(PushSubscription.id))).scalar_one() or 0
    )
    subscribed_users_count = (
        db.session.execute(
            db.select(db.func.count(db.func.distinct(PushSubscription.user_id)))
            .join(User, User.id == PushSubscription.user_id)
            .where(User.is_suspended.is_(False))
        ).scalar_one()
        or 0
    )

    form_data = {
        "title": "",
        "message": "",
        "link_url": "/items/browse",
        "audience": "all_active",
    }
    errors = {}

    if request.method == "POST":
        title = (request.form.get("title") or "").strip()
        message = (request.form.get("message") or "").strip()
        raw_link = (request.form.get("link_url") or "").strip()
        audience = (request.form.get("audience") or "all_active").strip()

        form_data = {
            "title": title,
            "message": message,
            "link_url": raw_link,
            "audience": audience,
        }

        if len(title) < 3 or len(title) > 80:
            errors["title"] = "Title must be between 3 and 80 characters."
        if len(message) < 3 or len(message) > 300:
            errors["message"] = "Message must be between 3 and 300 characters."
        if raw_link and (not raw_link.startswith("/") or raw_link.startswith("//") or len(raw_link) > 255):
            errors["link_url"] = "Link must be an internal path starting with '/' (for example, /items/browse)."
        if audience not in ("all_active", "subscribed"):
            errors["audience"] = "Select a valid target group."

        if not errors:
            safe_link = sanitize_internal_link(raw_link or "/borrow/notifications")
            result = send_admin_broadcast(
                admin_user_id=current_user.id,
                title=title,
                message=message,
                link_url=safe_link,
                audience=audience,
            )
            flash(
                f"Broadcast alert queued for {result['recipient_count']} member account(s).",
                "success",
            )
            return redirect(url_for("admin.broadcast"))

    recent_broadcasts = (
        db.session.execute(
            db.select(AdminAction)
            .options(selectinload(AdminAction.admin))
            .where(AdminAction.action_type == "broadcast_notification")
            .order_by(AdminAction.created_at.desc(), AdminAction.id.desc())
            .limit(10)
        )
        .scalars()
        .all()
    )

    status_code = 400 if request.method == "POST" and errors else 200
    return (
        render_template(
            "admin/broadcast.html",
            form_data=form_data,
            errors=errors,
            active_users_count=int(active_users_count),
            subscribed_devices_count=int(subscribed_devices_count),
            subscribed_users_count=int(subscribed_users_count),
            push_configured=is_push_configured(),
            recent_broadcasts=recent_broadcasts,
        ),
        status_code,
    )


@admin_bp.route("/audit-log")
@admin_required
def audit_log():
    """Show full audit log of every recorded admin action."""
    actions = (
        db.session.execute(
            db.select(AdminAction)
            .options(selectinload(AdminAction.admin))
            .order_by(AdminAction.created_at.desc(), AdminAction.id.desc())
            .limit(200)
        )
        .scalars()
        .all()
    )
    return render_template("admin/audit_log.html", actions=actions)
