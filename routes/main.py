"""
Main blueprint for public landing pages (Home).
"""

from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def home():
    """Render the editorial SWAPSPACE home page."""
    return render_template("home.html")
