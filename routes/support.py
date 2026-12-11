"""
Customer support blueprint for SWAPSPACE.

Signed-in users can send questions or complaints to SWAPSPACE admins and
read their submitted messages along with admin responses (linked from Alerts).
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from sqlalchemy.orm import selectinload
from wtforms import SelectField, StringField, TextAreaField
from wtforms.validators import AnyOf, DataRequired, Length

from extensions import db
from models import Notification, SUPPORT_CATEGORIES, SupportMessage, User

support_bp = Blueprint("support", __name__, url_prefix="/support")

SUPPORT_CATEGORY_LABELS = {
    "question": "Question",
    "complaint": "Complaint",
    "bug": "Technical problem",
    "other": "Other",
}


def _strip_text(value):
    """Trim leading and trailing spaces from form inputs before validation."""
    return value.strip() if isinstance(value, str) else value


class SupportForm(FlaskForm):
    """Customer question or complaint form with inline validation."""

    category = SelectField(
        "Topic",
        choices=[(key, label) for key, label in SUPPORT_CATEGORY_LABELS.items()],
        default="question",
        validators=[
            DataRequired(message="Choose a topic."),
            AnyOf(SUPPORT_CATEGORIES, message="Choose a valid topic."),
        ],
    )
    subject = StringField(
        "Subject",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Enter a short subject."),
            Length(min=3, max=120, message="Subject must be between 3 and 120 characters."),
        ],
    )
    message = TextAreaField(
        "Your question or complaint",
        filters=[_strip_text],
        validators=[
            DataRequired(message="Enter your question or complaint."),
            Length(min=5, max=1500, message="Message must be between 5 and 1,500 characters."),
        ],
    )


@support_bp.route("/", methods=["GET", "POST"], strict_slashes=False)
@login_required
def index():
    """Let signed-in users submit a support question/complaint and view past tickets."""
    form = SupportForm()

    if form.validate_on_submit():
        ticket = SupportMessage(
            user_id=current_user.id,
            category=form.category.data,
            subject=form.subject.data.strip(),
            message=form.message.data.strip(),
            status="open",
        )
        db.session.add(ticket)
        db.session.flush()

        # Notify active admins so new questions/complaints appear in Alerts too.
        topic_label = SUPPORT_CATEGORY_LABELS.get(ticket.category, "message").lower()
        active_admins = (
            db.session.execute(
                db.select(User).where(
                    User.role == "admin",
                    User.is_suspended.is_(False),
                    User.id != current_user.id,
                )
            )
            .scalars()
            .all()
        )
        for admin_user in active_admins:
            db.session.add(
                Notification(
                    user_id=admin_user.id,
                    message=f"New support {topic_label} from {current_user.name}: {ticket.subject}"[:300],
                    link_url=url_for("admin.support", status="open"),
                )
            )

        db.session.commit()
        flash(
            "Message sent to support. You will receive an alert when an admin responds.",
            "success",
        )
        return redirect(url_for("support.index"))

    tickets = (
        db.session.execute(
            db.select(SupportMessage)
            .options(selectinload(SupportMessage.replied_by))
            .where(SupportMessage.user_id == current_user.id)
            .order_by(SupportMessage.created_at.desc(), SupportMessage.id.desc())
        )
        .scalars()
        .all()
    )

    status_code = 400 if request.method == "POST" else 200
    return (
        render_template(
            "support/index.html",
            form=form,
            tickets=tickets,
            category_labels=SUPPORT_CATEGORY_LABELS,
        ),
        status_code,
    )


@support_bp.route("/<int:ticket_id>")
@login_required
def detail(ticket_id):
    """Display one support question/complaint and its admin response cleanly."""
    ticket = db.session.execute(
        db.select(SupportMessage)
        .options(
            selectinload(SupportMessage.user),
            selectinload(SupportMessage.replied_by),
        )
        .where(SupportMessage.id == ticket_id)
    ).scalar_one_or_none()

    if ticket is None:
        abort(404)

    if ticket.user_id != current_user.id and current_user.role != "admin":
        abort(403)

    return render_template(
        "support/detail.html",
        ticket=ticket,
        category_labels=SUPPORT_CATEGORY_LABELS,
    )
