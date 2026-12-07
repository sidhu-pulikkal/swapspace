"""
One-time database initialisation script for SWAPSPACE.

Run this script after creating the MySQL 8 database and user in MySQL Workbench
and setting DATABASE_URL in .env.
"""

import sys

from app import create_app
from extensions import db
import models  # noqa: F401 - ensures all SQLAlchemy models are registered before create_all()


def init_database():
    """Create all missing SWAPSPACE tables in the configured MySQL database."""
    app = create_app()
    with app.app_context():
        try:
            db.create_all()
        except Exception as exc:
            # Never print DATABASE_URL, passwords, or full connection strings on failure.
            print(f"Database initialisation failed ({type(exc).__name__}).")
            print("Check that:")
            print("1. MySQL 8 Server is running on 127.0.0.1:3306.")
            print("2. You ran the Workbench SQL to create swapspace_db and swapspace_user.")
            print("3. DATABASE_URL in .env matches your MySQL username and password.")
            sys.exit(1)

    table_names = sorted(db.metadata.tables.keys())
    print("Database tables verified/created:", ", ".join(table_names))


if __name__ == "__main__":
    init_database()
