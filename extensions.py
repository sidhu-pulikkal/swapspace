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

# Manages user login sessions (user loading added in Milestone 2).
login_manager = LoginManager()
login_manager.session_protection = "strong"
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(_user_id):
    """Temporary user loader for Milestone 0 before User model exists in Milestone 2."""
    return None
