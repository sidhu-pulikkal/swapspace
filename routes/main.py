"""
Main blueprint for public landing pages (Home).
"""

from flask import Blueprint, render_template
from sqlalchemy.orm import selectinload

from extensions import db
from models import Item, User

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    """Render the editorial SWAPSPACE home page with real recently listed active items."""
    recent_items = (
        db.session.execute(
            db.select(Item)
            .join(Item.owner)
            .options(selectinload(Item.images))
            .where(Item.status == "active", User.is_suspended.is_(False))
            .order_by(Item.created_at.desc(), Item.id.desc())
            .limit(6)
        )
        .scalars()
        .all()
    )
    return render_template("home.html", recent_items=recent_items)
