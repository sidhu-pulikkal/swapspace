"""
Database models (ORM tables) for SWAPSPACE.

An ORM (Object-Relational Mapper) lets us define MySQL tables as Python classes
so we never write raw SQL strings from user input.
"""

from datetime import datetime, timezone
from flask_login import UserMixin
from sqlalchemy import inspect as sa_inspect, text
from sqlalchemy.exc import OperationalError

from extensions import db


def utc_now():
    """Return the current UTC date and time (stored in DB, shown in IST)."""
    return datetime.now(timezone.utc)


def _upgrade_coord_precision(inspector, table_name, dialect_name):
    """Widen legacy 2-decimal coordinate columns to 6 decimals on Postgres/MySQL."""
    if not inspector.has_table(table_name):
        return
    cols_by_name = {col["name"]: col for col in inspector.get_columns(table_name)}
    specs = (
        ("latitude", "NUMERIC(8, 6)", table_name == "users"),
        ("longitude", "NUMERIC(9, 6)", table_name == "users"),
    )
    for col_name, target_type, is_nullable in specs:
        col = cols_by_name.get(col_name)
        if not col:
            continue
        if getattr(col.get("type"), "scale", None) == 6:
            continue
        if dialect_name == "postgresql":
            ddl = f"ALTER TABLE {table_name} ALTER COLUMN {col_name} TYPE {target_type}"
        elif dialect_name.startswith("mysql"):
            null_sql = "NULL" if is_nullable else "NOT NULL"
            ddl = f"ALTER TABLE {table_name} MODIFY COLUMN {col_name} {target_type} {null_sql}"
        else:
            continue
        with db.engine.begin() as conn:
            conn.execute(text(ddl))


def _ensure_table_columns(inspector, table_name, dialect_name, col_specs):
    """Idempotently add missing columns to an existing SQL table."""
    if not inspector.has_table(table_name):
        return
    existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
    for col_name, col_type in col_specs:
        if col_name in existing_cols:
            continue
        ddl = (
            f"ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS {col_name} {col_type}"
            if dialect_name == "postgresql"
            else f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}"
        )
        try:
            with db.engine.begin() as conn:
                conn.execute(text(ddl))
        except OperationalError:
            refreshed = {col["name"] for col in sa_inspect(db.engine).get_columns(table_name)}
            if col_name not in refreshed:
                raise


def ensure_schema_columns():
    """
    Create any missing tables and idempotently apply column additions/upgrades
    to already-provisioned local or cloud databases without altering existing data.
    """
    db.create_all()
    inspector = sa_inspect(db.engine)
    dialect_name = db.engine.dialect.name
    _ensure_table_columns(
        inspector,
        "users",
        dialect_name,
        (
            ("state_ut", "VARCHAR(80)"),
            ("district", "VARCHAR(80)"),
            ("house_flat", "VARCHAR(120)"),
            ("street", "VARCHAR(120)"),
            ("landmark", "VARCHAR(120)"),
            ("pincode", "VARCHAR(10)"),
        ),
    )
    _ensure_table_columns(
        inspector,
        "items",
        dialect_name,
        (
            ("security_deposit", "NUMERIC(10, 2)"),
            ("max_borrow_days", "INTEGER"),
            ("state_ut", "VARCHAR(80)"),
            ("district", "VARCHAR(80)"),
            ("house_flat", "VARCHAR(120)"),
            ("street", "VARCHAR(120)"),
            ("landmark", "VARCHAR(120)"),
            ("pincode", "VARCHAR(10)"),
        ),
    )
    _ensure_table_columns(
        inspector,
        "borrow_requests",
        dialect_name,
        (
            ("last_reminder_date", "DATE"),
            ("state_ut", "VARCHAR(80)"),
            ("district", "VARCHAR(80)"),
            ("house_flat", "VARCHAR(120)"),
            ("street", "VARCHAR(120)"),
            ("area_locality", "VARCHAR(120)"),
            ("landmark", "VARCHAR(120)"),
            ("pincode", "VARCHAR(10)"),
            ("latitude", "NUMERIC(8, 6)"),
            ("longitude", "NUMERIC(9, 6)"),
        ),
    )
    _upgrade_coord_precision(inspector, "users", dialect_name)
    _upgrade_coord_precision(inspector, "items", dialect_name)


# Allowed category and condition choices shared across items and browse routes.
ITEM_CATEGORIES = (
    "Tools",
    "Electronics",
    "Books",
    "Sports",
    "Household",
    "Camping",
    "Other",
)
ITEM_CONDITIONS = ("like_new", "good", "fair")
ITEM_MODES = ("free", "paid")
ITEM_STATUSES = ("active", "paused", "removed")
REQUEST_STATUSES = (
    "pending",
    "approved",
    "rejected",
    "cancelled",
    "handed_over",
    "returned",
)
SUPPORT_CATEGORIES = ("question", "complaint", "bug", "other")
SUPPORT_STATUSES = ("open", "answered")


class User(UserMixin, db.Model):
    """Registered student or neighbour account."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    state_ut = db.Column(db.String(80), nullable=True)
    district = db.Column(db.String(80), nullable=True)
    house_flat = db.Column(db.String(120), nullable=True)
    street = db.Column(db.String(120), nullable=True)
    area_label = db.Column(db.String(120), nullable=True)
    landmark = db.Column(db.String(120), nullable=True)
    pincode = db.Column(db.String(10), nullable=True)
    # Stored up to 6 decimal places for accurate map placement; public pages show approx. km only.
    latitude = db.Column(db.Numeric(8, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    role = db.Column(db.String(20), nullable=False, default="user")
    is_suspended = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    # Relationships
    items = db.relationship(
        "Item",
        back_populates="owner",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    borrow_requests = db.relationship(
        "BorrowRequest",
        back_populates="borrower",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    reviews_written = db.relationship(
        "Review",
        foreign_keys="Review.reviewer_id",
        back_populates="reviewer",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    reviews_received = db.relationship(
        "Review",
        foreign_keys="Review.reviewee_id",
        back_populates="reviewee",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    notifications = db.relationship(
        "Notification",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    admin_actions = db.relationship(
        "AdminAction",
        back_populates="admin",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    support_messages = db.relationship(
        "SupportMessage",
        foreign_keys="SupportMessage.user_id",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    push_subscriptions = db.relationship(
        "PushSubscription",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    @property
    def is_active(self):
        """Flask-Login uses is_active to block suspended users from signing in."""
        return not self.is_suspended

    @property
    def public_location_label(self):
        """Return non-sensitive area/district/state summary for public profile views."""
        parts = [p for p in (self.area_label, self.district, self.state_ut) if p]
        return ", ".join(parts) if parts else "Area not set yet"

    def __repr__(self):
        # Never expose email, phone, or password_hash in repr/logs.
        return f"<User id={self.id} role={self.role}>"


class Item(db.Model):
    """An item listed by a user for nearby borrowing."""

    __tablename__ = "items"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(40), nullable=False)
    condition = db.Column(db.String(20), nullable=False)
    mode = db.Column(db.String(10), nullable=False)
    price_per_day = db.Column(db.Numeric(10, 2), nullable=True)
    security_deposit = db.Column(db.Numeric(10, 2), nullable=True)
    max_borrow_days = db.Column(db.Integer, nullable=True)
    state_ut = db.Column(db.String(80), nullable=True, index=True)
    district = db.Column(db.String(80), nullable=True, index=True)
    house_flat = db.Column(db.String(120), nullable=True)
    street = db.Column(db.String(120), nullable=True)
    area_label = db.Column(db.String(120), nullable=False)
    landmark = db.Column(db.String(120), nullable=True)
    pincode = db.Column(db.String(10), nullable=True, index=True)
    latitude = db.Column(db.Numeric(8, 6), nullable=False)
    longitude = db.Column(db.Numeric(9, 6), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="active", index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    # Relationships
    owner = db.relationship("User", back_populates="items")
    images = db.relationship(
        "ItemImage",
        back_populates="item",
        order_by="ItemImage.sort_order.asc(), ItemImage.id.asc()",
        cascade="all, delete-orphan",
    )
    borrow_requests = db.relationship(
        "BorrowRequest",
        back_populates="item",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )
    reports = db.relationship(
        "Report",
        back_populates="item",
        lazy="dynamic",
    )

    @property
    def primary_image_url(self):
        """Return the display URL of the first uploaded image, if any."""
        if self.images:
            return self.images[0].url
        return None

    @property
    def public_location_label(self):
        """Return public non-exact location (area, district, state) hiding street/house no."""
        parts = [p for p in (self.area_label, self.district, self.state_ut) if p]
        return ", ".join(parts) if parts else self.area_label

    def __repr__(self):
        return f"<Item id={self.id} status={self.status}>"


class ItemImage(db.Model):
    """Photo attached to an item listing (maximum 4 photos per item)."""

    __tablename__ = "item_images"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(
        db.Integer,
        db.ForeignKey("items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    filename = db.Column(db.String(500), nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    item = db.relationship("Item", back_populates="images")

    @property
    def url(self):
        """Return public photo URL (Vercel Blob HTTPS URL or local static path)."""
        if self.filename.startswith(("http://", "https://")):
            return self.filename
        return f"/static/uploads/{self.filename}"

    def __repr__(self):
        return f"<ItemImage id={self.id} item_id={self.item_id}>"


class BorrowRequest(db.Model):
    """A request from a borrower to borrow an owner's item across specific dates."""

    __tablename__ = "borrow_requests"

    id = db.Column(db.Integer, primary_key=True)
    item_id = db.Column(
        db.Integer,
        db.ForeignKey("items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    borrower_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    message = db.Column(db.String(300), nullable=True)
    state_ut = db.Column(db.String(80), nullable=True)
    district = db.Column(db.String(80), nullable=True)
    house_flat = db.Column(db.String(120), nullable=True)
    street = db.Column(db.String(120), nullable=True)
    area_locality = db.Column(db.String(120), nullable=True)
    landmark = db.Column(db.String(120), nullable=True)
    pincode = db.Column(db.String(10), nullable=True)
    latitude = db.Column(db.Numeric(8, 6), nullable=True)
    longitude = db.Column(db.Numeric(9, 6), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="pending", index=True)
    decision_reason = db.Column(db.String(300), nullable=True)
    decided_at = db.Column(db.DateTime(timezone=True), nullable=True)
    handed_over_at = db.Column(db.DateTime(timezone=True), nullable=True)
    returned_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_reminder_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    # Relationships
    item = db.relationship("Item", back_populates="borrow_requests")
    borrower = db.relationship("User", back_populates="borrow_requests")
    reviews = db.relationship(
        "Review",
        back_populates="borrow_request",
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<BorrowRequest id={self.id} item_id={self.item_id} status={self.status}>"


class Review(db.Model):
    """Post-return rating and comment (at most one review per user per request)."""

    __tablename__ = "reviews"
    __table_args__ = (
        db.UniqueConstraint(
            "request_id",
            "reviewer_id",
            name="uq_reviews_request_reviewer",
        ),
        db.CheckConstraint(
            "rating >= 1 AND rating <= 5",
            name="ck_reviews_rating_range",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    request_id = db.Column(
        db.Integer,
        db.ForeignKey("borrow_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reviewer_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reviewee_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    # Relationships
    borrow_request = db.relationship("BorrowRequest", back_populates="reviews")
    reviewer = db.relationship(
        "User",
        foreign_keys=[reviewer_id],
        back_populates="reviews_written",
    )
    reviewee = db.relationship(
        "User",
        foreign_keys=[reviewee_id],
        back_populates="reviews_received",
    )

    def __repr__(self):
        return f"<Review id={self.id} request_id={self.request_id} rating={self.rating}>"


class Report(db.Model):
    """User-submitted report against an item or user for admin review."""

    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reported_user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    item_id = db.Column(
        db.Integer,
        db.ForeignKey("items.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reason = db.Column(db.String(100), nullable=False)
    details = db.Column(db.String(500), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    resolution_note = db.Column(db.String(300), nullable=True)
    resolved_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    resolved_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    # Relationships
    reporter = db.relationship("User", foreign_keys=[reporter_id])
    reported_user = db.relationship("User", foreign_keys=[reported_user_id])
    resolved_by = db.relationship("User", foreign_keys=[resolved_by_id])
    item = db.relationship("Item", back_populates="reports")

    def __repr__(self):
        return f"<Report id={self.id} status={self.status}>"


class AdminAction(db.Model):
    """Permanent audit log entry recorded for every admin moderation decision."""

    __tablename__ = "admin_actions"

    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    action_type = db.Column(db.String(50), nullable=False)
    target_type = db.Column(db.String(30), nullable=False)
    target_id = db.Column(db.Integer, nullable=False)
    note = db.Column(db.String(300), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    admin = db.relationship("User", back_populates="admin_actions")

    def __repr__(self):
        return f"<AdminAction id={self.id} action={self.action_type}>"


class Notification(db.Model):
    """In-app notification shown in the user's notification list and navbar count."""

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message = db.Column(db.String(300), nullable=False)
    link_url = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    user = db.relationship("User", back_populates="notifications")

    def __repr__(self):
        return f"<Notification id={self.id} is_read={self.is_read}>"


class SupportMessage(db.Model):
    """Customer question or complaint submitted to SWAPSPACE admins."""

    __tablename__ = "support_messages"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category = db.Column(db.String(30), nullable=False, default="question")
    subject = db.Column(db.String(120), nullable=False)
    message = db.Column(db.String(1500), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="open", index=True)
    admin_reply = db.Column(db.String(1500), nullable=True)
    replied_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    replied_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    user = db.relationship("User", foreign_keys=[user_id], back_populates="support_messages")
    replied_by = db.relationship("User", foreign_keys=[replied_by_id])

    def __repr__(self):
        return f"<SupportMessage id={self.id} status={self.status}>"


class PushSubscription(db.Model):
    """Saved Web Push endpoint and encryption keys for a user's browser or Android app."""

    __tablename__ = "push_subscriptions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    endpoint = db.Column(db.String(500), nullable=False, unique=True)
    p256dh = db.Column(db.String(255), nullable=False)
    auth = db.Column(db.String(255), nullable=False)
    user_agent = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    user = db.relationship("User", back_populates="push_subscriptions")

    def __repr__(self):
        return f"<PushSubscription id={self.id} user_id={self.user_id}>"
