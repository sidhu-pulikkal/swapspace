"""
Reviews and Trust Score blueprint for SWAPSPACE.
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from flask_wtf import FlaskForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
from wtforms import SelectField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional

from extensions import db
from models import BorrowRequest, Item, Notification, Report, Review

reviews_bp = Blueprint("reviews", __name__)


def _strip_text(value):
    return value.strip() if isinstance(value, str) else value


def compute_trust_summary(user_id):
    """
    Compute Trust Score and visible inputs for a user:
    - Start at 50
    - +4 per completed exchange (max +24)
    - + (average rating - 3) * 10
    - -10 per upheld report (max -30)
    - Clamped 0 to 100
    Labels: New member (< 3 reviews), Building (< 60), Trusted (60-79), Highly trusted (80+).
    """
    completed_exchanges = int(
        db.session.execute(
            db.select(db.func.count(BorrowRequest.id))
            .join(BorrowRequest.item)
            .where(
                BorrowRequest.status == "returned",
                db.or_(
                    BorrowRequest.borrower_id == user_id,
                    Item.owner_id == user_id,
                ),
            )
        ).scalar_one()
        or 0
    )

    ratings = (
        db.session.execute(
            db.select(Review.rating).where(Review.reviewee_id == user_id)
        )
        .scalars()
        .all()
    )
    review_count = len(ratings)
    avg_rating = (sum(ratings) / review_count) if review_count > 0 else None

    upheld_reports = int(
        db.session.execute(
            db.select(db.func.count(Report.id)).where(
                Report.reported_user_id == user_id,
                Report.status == "resolved",
            )
        ).scalar_one()
        or 0
    )

    exchange_bonus = min(completed_exchanges * 4, 24)
    rating_delta = ((avg_rating - 3.0) * 10.0) if avg_rating is not None else 0.0
    report_penalty = min(upheld_reports * 10, 30)

    raw_score = 50 + exchange_bonus + rating_delta - report_penalty
    score = max(0, min(100, round(raw_score)))

    if review_count < 3:
        label = "New member"
        tone = "neutral"
        display_score = None
    elif score < 60:
        label = "Building"
        tone = "warning"
        display_score = score
    elif score < 80:
        label = "Trusted"
        tone = "info"
        display_score = score
    else:
        label = "Highly trusted"
        tone = "success"
        display_score = score

    return {
        "score": score,
        "display_score": display_score,
        "label": label,
        "tone": tone,
        "completed_exchanges": completed_exchanges,
        "review_count": review_count,
        "avg_rating": round(avg_rating, 1) if avg_rating is not None else None,
        "upheld_reports": upheld_reports,
    }


class ReviewForm(FlaskForm):
    """Form to rate the other party (1 to 5 stars) after an item is returned."""

    rating = SelectField(
        "Rating (1 to 5 stars)",
        choices=[
            ("5", "5 — Excellent"),
            ("4", "4 — Good"),
            ("3", "3 — Okay"),
            ("2", "2 — Poor"),
            ("1", "1 — Very poor"),
        ],
        validators=[DataRequired(message="Select a star rating.")],
    )
    comment = TextAreaField(
        "Comment (optional)",
        filters=[_strip_text],
        validators=[
            Optional(),
            Length(max=300, message="Comment must be 300 characters or fewer."),
        ],
    )


@reviews_bp.route("/reviews/request/<int:request_id>", methods=["GET", "POST"])
@login_required
def leave_review(request_id):
    """Allow the borrower or owner to leave one review after return."""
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
    if not (is_borrower or is_owner):
        abort(403)

    if req.status != "returned":
        flash("You can leave a review only after the item is returned.", "warning")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    existing = db.session.execute(
        db.select(Review.id).where(
            Review.request_id == req.id,
            Review.reviewer_id == current_user.id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        flash("You have already reviewed this exchange.", "info")
        return redirect(url_for("borrow.request_detail", request_id=req.id))

    reviewee = req.item.owner if is_borrower else req.borrower
    form = ReviewForm()

    if form.validate_on_submit():
        rating_val = int(form.rating.data)
        if rating_val < 1 or rating_val > 5:
            form.rating.errors.append("Rating must be between 1 and 5.")
        else:
            review = Review(
                request_id=req.id,
                reviewer_id=current_user.id,
                reviewee_id=reviewee.id,
                rating=rating_val,
                comment=form.comment.data or None,
            )
            db.session.add(review)
            db.session.add(
                Notification(
                    user_id=reviewee.id,
                    message=f"{current_user.name} left a {rating_val}-star review for '{req.item.title}'.",
                    link_url=url_for("profile.public_profile", user_id=reviewee.id),
                )
            )
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("You have already reviewed this exchange.", "info")
                return redirect(url_for("borrow.request_detail", request_id=req.id))

            flash("Review submitted.", "success")
            return redirect(url_for("borrow.request_detail", request_id=req.id))

    status_code = 400 if request.method == "POST" else 200
    return (
        render_template(
            "reviews/form.html",
            req=req,
            reviewee=reviewee,
            form=form,
        ),
        status_code,
    )


@reviews_bp.route("/trust")
def how_trust_works():
    """Explain the SWAPSPACE Trust Score formula and labels transparently."""
    return render_template("reviews/how_trust_works.html")
