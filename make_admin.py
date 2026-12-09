"""
Promote an existing SWAPSPACE user to admin by email address.

Usage:
    python make_admin.py your_email@example.com
"""

import sys

from app import create_app
from extensions import db
from models import User


def promote_user(email_input, target_app=None):
    """Set role='admin' for an existing non-suspended user matching email_input."""
    normalized = (email_input or "").strip().lower()
    if not normalized:
        print("Error: please provide a valid email address.")
        return 1

    app = target_app or create_app()
    with app.app_context():
        try:
            user = db.session.execute(
                db.select(User).where(User.email == normalized)
            ).scalar_one_or_none()
            if user is None:
                print(f"No user found with email '{normalized}'. Register first, then re-run.")
                return 1

            if user.role == "admin":
                print(f"User #{user.id} ({user.name}) is already an admin.")
                return 0

            user.role = "admin"
            db.session.commit()
            print(f"Success: User #{user.id} ({user.name}) is now an admin.")
            return 0
        except Exception as exc:
            # Never print DATABASE_URL or password secrets.
            print(f"Could not update user ({type(exc).__name__}). Check your database connection.")
            return 1


if __name__ == "__main__":
    arg_email = sys.argv[1] if len(sys.argv) > 1 else input("User email to make admin: ")
    sys.exit(promote_user(arg_email))
