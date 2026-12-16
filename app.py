"""
Main Flask application factory and WSGI/Vercel entry point for SWAPSPACE.
"""

import hmac
import os
import threading

from authlib.integrations.flask_client import OAuth
from flask import Flask, abort, jsonify, render_template, request, send_from_directory, session, url_for
from flask_login import current_user, login_required, user_loaded_from_cookie
from flask_wtf.csrf import CSRFError
from sqlalchemy.pool import NullPool
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config
from extensions import csrf, db, login_manager
from india_locations import estimate_indian_coordinates, get_districts_for_state
from push_service import is_push_configured, register_push_hooks, run_due_and_overdue_reminders
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.borrow import borrow_bp
from routes.items import items_bp
from routes.main import main_bp
from routes.profile import profile_bp
from routes.reviews import reviews_bp
from routes.support import support_bp
from utils import (
    format_date_ist,
    format_datetime_ist,
    format_distance_km,
    format_inr,
    user_has_phone,
)


def create_app(config_class=Config):
    """
    Build and configure the Flask application instance.
    Using a factory function makes configuration checks and testing clean.
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Stop immediately with a helpful message if required settings are missing.
    config_class.validate(app.config)

    # Configure resilient SQL connection pooling without altering SQLite in-memory tests.
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI") or ""
    if not app.config.get("SQLALCHEMY_ENGINE_OPTIONS") and not db_uri.startswith("sqlite"):
        if os.environ.get("VERCEL"):
            app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
                "poolclass": NullPool,
                "pool_pre_ping": True,
            }
        else:
            app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
                "pool_pre_ping": True,
                "pool_recycle": 280,
            }

    # Trust reverse-proxy HTTPS headers when deployed behind Vercel edge routing.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Ensure the local upload directory exists when running on a writable filesystem.
    if not os.path.isdir(app.config["UPLOAD_FOLDER"]):
        try:
            os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        except OSError:
            pass

    # Attach shared extensions to this Flask app.
    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    @user_loaded_from_cookie.connect_via(app)
    def _mark_restored_session_permanent(sender, user):
        """Keep sessions restored from the remember-me cookie permanent for 30 days."""
        session.permanent = True

    # Configure Google OAuth 2.0 / OpenID Connect when credentials are set.
    oauth = OAuth(app)
    if app.config.get("GOOGLE_CLIENT_ID") and app.config.get("GOOGLE_CLIENT_SECRET"):
        oauth.register(
            name="google",
            client_id=app.config["GOOGLE_CLIENT_ID"],
            client_secret=app.config["GOOGLE_CLIENT_SECRET"],
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "openid email profile"},
        )
        app.extensions["swapspace_google_oauth"] = oauth.google
    else:
        app.extensions["swapspace_google_oauth"] = None

    # Register SQLAlchemy models and Web Push commit hooks without connecting yet.
    with app.app_context():
        import models  # noqa: F401
        register_push_hooks()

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
    app.register_blueprint(support_bp)
    app.register_blueprint(admin_bp)

    schema_lock = threading.Lock()
    app.extensions["swapspace_schema_ready"] = False

    @app.before_request
    def ensure_database_schema():
        """Create missing database tables and columns once per live worker on first page request."""
        if app.config.get("TESTING") or app.extensions.get("swapspace_schema_ready"):
            return None
        if request.endpoint in (
            "static",
            "favicon",
            "healthz",
            "manifest",
            "service_worker",
            "assetlinks",
            "offline",
            "download_apk",
        ):
            return None
        from models import ensure_schema_columns

        with schema_lock:
            if not app.extensions.get("swapspace_schema_ready"):
                ensure_schema_columns()
                app.extensions["swapspace_schema_ready"] = True
        return None

    @app.route("/favicon.ico")
    @app.route("/favicon.png")
    def favicon():
        """Serve the app SVG icon directly so browser icon requests never 404."""
        return app.send_static_file("favicon.svg")

    @app.route("/manifest.webmanifest")
    def manifest():
        """Serve the Progressive Web App manifest for Android installation and TWA."""
        resp = app.send_static_file("manifest.webmanifest")
        resp.mimetype = "application/manifest+json"
        return resp

    @app.route("/sw.js")
    def service_worker():
        """Serve the CSRF-safe service worker from root scope (/)."""
        resp = app.send_static_file("sw.js")
        resp.mimetype = "application/javascript"
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["Service-Worker-Allowed"] = "/"
        return resp

    @app.route("/offline")
    def offline():
        """Serve a crisp offline screen when the mobile device loses network access."""
        return render_template("errors/offline.html")

    @app.route("/download/swapspace.apk")
    def download_apk():
        """Serve the signed Android APK directly with proper APK MIME headers."""
        downloads_dir = os.path.join(app.static_folder, "downloads")
        if not os.path.isfile(os.path.join(downloads_dir, "swapspace.apk")):
            abort(404)
        return send_from_directory(
            downloads_dir,
            "swapspace.apk",
            as_attachment=True,
            download_name="swapspace.apk",
            mimetype="application/vnd.android.package-archive",
        )

    @app.route("/.well-known/assetlinks.json")
    def assetlinks():
        """
        Publish Digital Asset Links so Chrome verifies the SWAPSPACE Android APK
        and hides the browser address bar inside Trusted Web Activity mode.
        """
        package_name = app.config.get("ANDROID_PACKAGE_NAME") or "app.swapspace.mangaluru"
        raw_prints = app.config.get("ANDROID_SHA256_FINGERPRINTS") or ""
        fingerprints = [fp.strip().upper() for fp in raw_prints.split(",") if fp.strip()]
        payload = [
            {
                "relation": ["delegate_permission/common.handle_all_urls"],
                "target": {
                    "namespace": "android_app",
                    "package_name": package_name,
                    "sha256_cert_fingerprints": fingerprints,
                },
            }
        ]
        return jsonify(payload), 200

    @app.route("/healthz")
    def healthz():
        """Verify application startup and database reachability without leaking secrets."""
        try:
            db.session.execute(db.select(1)).scalar_one()
            return jsonify({"status": "ok", "database": "ok"}), 200
        except Exception:
            return jsonify({"status": "degraded", "database": "unavailable"}), 503

    @app.route("/api/locations/districts")
    def api_districts():
        """Return districts filtered by selected Indian State or Union Territory."""
        state_ut = (request.args.get("state_ut") or request.args.get("state") or "").strip()
        districts = get_districts_for_state(state_ut) if state_ut else []
        return jsonify({"state_ut": state_ut, "districts": districts}), 200

    @app.route("/api/locations/estimate")
    @login_required
    def api_estimate_location():
        """Estimate approximate coordinates inside India from structured address text."""
        state_ut = (request.args.get("state_ut") or "").strip()
        district = (request.args.get("district") or "").strip()
        locality = (request.args.get("locality") or "").strip()
        street = (request.args.get("street") or "").strip()
        pincode = (request.args.get("pincode") or "").strip()

        lat_dec, lng_dec, source = estimate_indian_coordinates(
            state_ut=state_ut,
            district=district,
            locality=locality,
            pincode=pincode,
            street=street,
            allow_external=not bool(app.config.get("TESTING")),
        )
        return (
            jsonify(
                {
                    "ok": True,
                    "latitude": f"{lat_dec:.6f}",
                    "longitude": f"{lng_dec:.6f}",
                    "source": source,
                }
            ),
            200,
        )

    @app.route("/internal/cron/borrow-reminders", methods=["GET", "POST"])
    @csrf.exempt
    def cron_borrow_reminders():
        """
        Daily scheduled job endpoint triggered by Vercel Schedules.
        Requires Authorization: Bearer <CRON_SECRET> and sends due-today / overdue alerts.
        """
        cron_secret = (app.config.get("CRON_SECRET") or "").strip()
        auth_header = (request.headers.get("Authorization") or "").strip()
        if not cron_secret or not auth_header.startswith("Bearer "):
            return jsonify({"ok": False, "error": "Unauthorized"}), 401
        supplied_token = auth_header[7:].strip()
        if not hmac.compare_digest(supplied_token, cron_secret):
            return jsonify({"ok": False, "error": "Unauthorized"}), 401

        summary = run_due_and_overdue_reminders()
        return jsonify({"ok": True, **summary}), 200

    def _android_app_state():
        """Return (package_name, is_in_app_request) without leaking package name in DOM."""
        package_name = app.config.get("ANDROID_PACKAGE_NAME") or "app.swapspace.mangaluru"
        requested_with = (request.headers.get("X-Requested-With") or "").strip().lower()
        ref = (request.headers.get("Referer") or "").strip().lower()
        is_in_app = (
            requested_with == package_name.lower()
            or ref.startswith(f"android-app://{package_name.lower()}")
        )
        return package_name, is_in_app

    @app.context_processor
    def inject_shared_template_context():
        """Make unread in-app notification count and app environment available in templates."""
        app_env = app.config.get("APP_ENV", "development")
        android_package_name, is_android_app_request = _android_app_state()
        unread_count = 0
        if current_user.is_authenticated:
            from models import Notification

            try:
                count = db.session.execute(
                    db.select(db.func.count(Notification.id)).where(
                        Notification.user_id == current_user.id,
                        Notification.is_read.is_(False),
                    )
                ).scalar_one()
                unread_count = int(count or 0)
            except Exception:
                unread_count = 0
        return {
            "unread_notifications_count": unread_count,
            "app_env": app_env,
            "google_oauth_enabled": app.extensions.get("swapspace_google_oauth") is not None,
            "android_apk_url": app.config.get("ANDROID_APK_URL") or "",
            "android_package_name": android_package_name,
            "is_android_app_request": is_android_app_request,
            "user_has_phone": user_has_phone(current_user),
            "push_configured": is_push_configured(app.config),
            "vapid_public_key": app.config.get("VAPID_PUBLIC_KEY") or "",
            "og_image_url": request.url_root.rstrip("/") + url_for("static", filename="icons/og-share.png"),
        }

    @app.after_request
    def apply_security_and_cache_headers(response):
        """Attach baseline browser security headers and safe cache directives."""
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=(self)"
        )
        _, is_android_app_request = _android_app_state()
        if request.endpoint == "service_worker":
            response.headers["Cache-Control"] = "no-cache"
        elif request.endpoint in ("assetlinks", "manifest"):
            response.headers["Cache-Control"] = "public, max-age=300"
        elif request.path.startswith("/static/") or request.endpoint == "favicon":
            response.headers.setdefault("Cache-Control", "public, max-age=3600")
        elif is_android_app_request or current_user.is_authenticated:
            response.headers.setdefault("Cache-Control", "no-store")
        return response

    # Custom error pages (never expose stack traces).
    @app.errorhandler(CSRFError)
    def handle_csrf_error(_error):
        return render_template("errors/400.html"), 400

    @app.errorhandler(403)
    def forbidden_error(_error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found_error(_error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def payload_too_large_error(_error):
        return render_template("errors/413.html"), 413

    @app.errorhandler(500)
    def internal_error(_error):
        try:
            db.session.rollback()
        except Exception:
            pass
        return render_template("errors/500.html"), 500

    return app


# Top-level Flask instance so WSGI runners and Vercel can import app directly.
app = create_app()


if __name__ == "__main__":
    # Local development server entry point.
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=app.config["DEBUG"],
    )
