"""
Application configuration for SWAPSPACE.

This module loads settings from the .env file so sensitive values like
SECRET_KEY and DATABASE_URL stay outside source code.
"""

import os
from dotenv import load_dotenv

# Base directory of the project (D:\studies\swapspace).
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load environment variables from .env if the file exists.
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    """Base configuration shared across the local Flask application."""

    APP_ENV = os.environ.get("APP_ENV", "development").strip().lower()

    # Debug mode is allowed only when explicitly requested and never in production.
    DEBUG = (os.environ.get("FLASK_DEBUG") == "1") and (APP_ENV != "production")

    # Secret settings read from environment variables (never hardcoded here).
    SECRET_KEY = os.environ.get("SECRET_KEY", "").strip()
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "").strip()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Session cookie security settings.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Upload limits: 3 MB per image (checked in Milestone 4), 16 MB max per HTTP request.
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    MAX_IMAGE_BYTES = 3 * 1024 * 1024
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    @staticmethod
    def validate(app_config):
        """
        Verify required environment variables without printing any secret values.
        Raises a clear RuntimeError if configuration is incomplete.
        """
        secret_key = app_config.get("SECRET_KEY") or ""
        if not secret_key:
            raise RuntimeError(
                "SECRET_KEY is missing. Copy .env.example to .env and set a random "
                "SECRET_KEY that is at least 32 characters long."
            )
        if len(secret_key) < 32:
            raise RuntimeError(
                "SECRET_KEY is too short. Set a random SECRET_KEY of at least "
                "32 characters in your .env file."
            )

        database_url = app_config.get("SQLALCHEMY_DATABASE_URI") or ""
        if not database_url:
            raise RuntimeError(
                "DATABASE_URL is missing. Set DATABASE_URL in your .env file "
                "(see .env.example for the MySQL format)."
            )
