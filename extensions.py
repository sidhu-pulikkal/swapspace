"""
Shared Flask extensions for SWAPSPACE.

Extensions are created here without an app instance, then attached inside
create_app() in app.py. This avoids circular import issues as blueprints grow.
"""

from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

# Database ORM (Object-Relational Mapper) for MySQL tables (used from Milestone 1).
db = SQLAlchemy()

# Protects every POST form against Cross-Site Request Forgery (CSRF) attacks.
csrf = CSRFProtect()

# Manages user login sessions.
login_manager = LoginManager()
login_manager.session_protection = "strong"
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to continue."
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    """
    Reload the logged-in user from the session cookie on each request.
    Returns None if the user no longer exists or has been suspended.
    """
    from models import User

    try:
        parsed_id = int(user_id)
    except (TypeError, ValueError):
        return None

    user = db.session.get(User, parsed_id)
    if user is None or user.is_suspended:
        return None
    return user
