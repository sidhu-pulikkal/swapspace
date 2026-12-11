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
    """Create all missing SWAPSPACE tables in the configured database."""
    app = create_app()
    with app.app_context():
        try:
            db.create_all()
            models.ensure_schema_columns()
        except Exception as exc:
            # Never print DATABASE_URL, passwords, or full connection strings on failure.
            print(f"Database initialisation failed ({type(exc).__name__}).")
            print("Check that:")
            print("1. Your MySQL 8 or PostgreSQL server is running and reachable.")
            print("2. The target database and user exist and have table permissions.")
            print("3. DATABASE_URL in .env matches your database username and password.")
            sys.exit(1)

    table_names = sorted(db.metadata.tables.keys())
    print("Database tables verified/created:", ", ".join(table_names))


if __name__ == "__main__":
    init_database()
