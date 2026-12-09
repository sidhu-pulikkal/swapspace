"""
Main Flask application factory and local entry point for SWAPSPACE.
"""

import os
from flask import Flask, render_template
from flask_login import current_user

from config import Config
from extensions import csrf, db, login_manager
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.borrow import borrow_bp
from routes.items import items_bp
from routes.main import main_bp
from routes.profile import profile_bp
from routes.reviews import reviews_bp
from utils import format_date_ist, format_datetime_ist, format_distance_km, format_inr


def create_app(config_class=Config):
    """
    Build and configure the Flask application instance.
    Using a factory function makes configuration checks and testing clean.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Stop immediately with a helpful message if required .env settings are missing.
    config_class.validate(app.config)

    # Ensure the upload directory exists when running on a writable filesystem.
    if not os.path.isdir(app.config["UPLOAD_FOLDER"]):
        try:
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        except OSError:
            pass

    # Attach shared extensions to this Flask app.
    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    # Register SQLAlchemy models with metadata without connecting until queried.
    with app.app_context():
        import models  # noqa: F401

    # Register Jinja2 template filters for Indian currency, IST dates, and distances.
    app.jinja_env.filters["inr"] = format_inr
    app.jinja_env.filters["date_ist"] = format_date_ist
    app.jinja_env.filters["datetime_ist"] = format_datetime_ist
    app.jinja_env.filters["distance_km"] = format_distance_km

    # Register route blueprints.
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(items_bp)
    app.register_blueprint(borrow_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_unread_notifications():
        """Make unread in-app notification count available in the base navbar."""
        if current_user.is_authenticated:
            from models import Notification

            count = db.session.execute(
                db.select(db.func.count(Notification.id)).where(
                    Notification.user_id == current_user.id,
                    Notification.is_read.is_(False),
                )
            ).scalar_one()
            return {"unread_notifications_count": int(count or 0)}
        return {"unread_notifications_count": 0}

    # Custom error pages (never expose stack traces).
    @app.errorhandler(403)
    def forbidden_error(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found_error(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_error):
        try:
            db.session.rollback()
        except Exception:
            pass
        return render_template("errors/500.html"), 500

    return app


# Top-level Flask instance so WSGI runners (and Vercel) can import app directly.
app = create_app()


if __name__ == "__main__":
    # Listen on 127.0.0.1 only because SWAPSPACE is a local student testing MVP.
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=app.config["DEBUG"],
    )
