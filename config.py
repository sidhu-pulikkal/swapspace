"""
Application configuration for SWAPSPACE.

This module loads settings from the .env file so sensitive values like
SECRET_KEY and DATABASE_URL stay outside source code.
"""

from datetime import timedelta
import os
from dotenv import load_dotenv

# Base directory of the project (D:\studies\swapspace).
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Load environment variables from .env if the file exists (ignored in Git).
load_dotenv(os.path.join(BASE_DIR, ".env"))


def normalize_database_url(raw_url):
    """
    Normalise Postgres or MySQL URLs for SQLAlchemy 2.
    Converts legacy postgres:// or bare postgresql:// schemes to postgresql+psycopg://
    while keeping mysql+pymysql:// and sqlite:/// URLs unchanged.
    """
    url = (raw_url or "").strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def _resolve_database_url():
    """
    Read DATABASE_URL first, then standard Vercel Postgres pool/direct variables.
    Prefer pooled URLs on Vercel serverless deployments when provided.
    """
    env_order = (
        ("DATABASE_URL_POOLED", "DATABASE_URL", "POSTGRES_URL", "POSTGRES_PRISMA_URL")
        if os.environ.get("VERCEL")
        else ("DATABASE_URL", "DATABASE_URL_POOLED", "POSTGRES_URL", "POSTGRES_PRISMA_URL")
    )
    for env_name in env_order:
        candidate = (os.environ.get(env_name) or "").strip()
        if candidate:
            return normalize_database_url(candidate)
    return ""


class Config:
    """Base configuration shared across local and production Flask environments."""

    APP_ENV = os.environ.get("APP_ENV", "development").strip().lower()

    # Debug mode is allowed only when explicitly requested and never in production.
    DEBUG = (os.environ.get("FLASK_DEBUG") == "1") and (APP_ENV != "production")

    # Secret settings read from environment variables (never hardcoded here).
    SECRET_KEY = os.environ.get("SECRET_KEY", "").strip()
    SQLALCHEMY_DATABASE_URI = _resolve_database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Optional Vercel Blob storage token for cloud photo uploads.
    BLOB_READ_WRITE_TOKEN = os.environ.get("BLOB_READ_WRITE_TOKEN", "").strip()

    # Optional Google OAuth 2.0 / OpenID Connect settings for Google sign-in.
    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    GOOGLE_REDIRECT_URI = os.environ.get("GOOGLE_REDIRECT_URI", "").strip()

    # Optional Web Push (VAPID) credentials for browser and Android notifications.
    VAPID_PUBLIC_KEY = os.environ.get("VAPID_PUBLIC_KEY", "").strip()
    VAPID_PRIVATE_KEY = os.environ.get("VAPID_PRIVATE_KEY", "").strip()
    VAPID_SUBJECT = (
        os.environ.get("VAPID_SUBJECT", "").strip() or "mailto:swapspaceadmin@gmail.com"
    )

    # Secret bearer token required for scheduled daily reminder jobs (/internal/cron/...).
    CRON_SECRET = os.environ.get("CRON_SECRET", "").strip()

    # Android Trusted Web Activity (TWA) & APK download link configuration.
    ANDROID_PACKAGE_NAME = (
        os.environ.get("ANDROID_PACKAGE_NAME", "").strip() or "app.swapspace.mangaluru"
    )
    ANDROID_SHA256_FINGERPRINTS = os.environ.get("ANDROID_SHA256_FINGERPRINTS", "").strip() or (
        "FC:15:F2:1E:53:E3:E8:EC:9A:0C:46:BD:3A:84:9E:45:76:29:A8:BF:B4:CF:83:D2:7F:D2:D4:B8:36:50:78:FC"
    )
    ANDROID_APK_URL = (
        os.environ.get("ANDROID_APK_URL", "").strip() or "/download/swapspace.apk"
    )

    # Session cookie and CSRF protection settings.
    # Relax strict HTTPS Referer-header check because reverse proxies and privacy
    # browsers can strip Referer even when the signed CSRF token and SameSite cookie are valid.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = (APP_ENV == "production") and (
        bool(os.environ.get("VERCEL")) or os.environ.get("FORCE_HTTPS_COOKIES") == "1"
    )
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)
    REMEMBER_COOKIE_DURATION = timedelta(days=30)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    WTF_CSRF_SSL_STRICT = False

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
