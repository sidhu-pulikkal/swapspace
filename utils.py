"""
Formatting and shared helper functions for SWAPSPACE templates and routes.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from io import BytesIO
import math
import os
import re
import uuid

from PIL import Image, ImageOps, UnidentifiedImageError

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover - Python 3.11+ includes zoneinfo
    ZoneInfo = None
    ZoneInfoNotFoundError = Exception


ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
_PIL_FORMAT_TO_EXT = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
_PIL_FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
}
MAX_ITEM_PHOTOS = 4
MAX_IMAGE_SIDE_PX = 1600


def save_verified_image(
    file_storage,
    upload_folder,
    max_bytes=3 * 1024 * 1024,
    blob_token=None,
):
    """
    Validate an uploaded image using Pillow, strip all metadata by re-saving,
    and store it either in Vercel Blob (when BLOB_READ_WRITE_TOKEN is active)
    or in local static/uploads/ under a random filename.
    Raises ValueError with a plain message if validation fails.
    """
    original_name = (file_storage.filename or "").strip()
    if not original_name:
        raise ValueError("Empty filename.")

    _, ext = os.path.splitext(original_name.lower())
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("Only jpg, jpeg, png, and webp images are allowed.")

    raw_bytes = file_storage.read()
    if not raw_bytes:
        raise ValueError("Uploaded image file is empty.")
    if len(raw_bytes) > max_bytes:
        raise ValueError("Each photo must be 3 MB or smaller.")

    try:
        with Image.open(BytesIO(raw_bytes)) as probe_img:
            probe_img.verify()
        with Image.open(BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
            if img_format not in _PIL_FORMAT_TO_EXT:
                raise ValueError("Image format must be JPG, PNG, or WEBP.")

            # Apply orientation before stripping EXIF metadata so phone photos stay upright.
            clean_img = ImageOps.exif_transpose(img)
            clean_img.thumbnail((MAX_IMAGE_SIDE_PX, MAX_IMAGE_SIDE_PX))

            # Build a fresh pixel-only image so no EXIF, GPS, or text chunks survive.
            if img_format == "JPEG":
                if clean_img.mode not in ("RGB", "L"):
                    clean_img = clean_img.convert("RGB")
            elif clean_img.mode not in ("RGB", "RGBA", "L", "LA"):
                clean_img = clean_img.convert("RGBA")

            pixel_clean = Image.new(clean_img.mode, clean_img.size)
            pixel_clean.putdata(list(clean_img.getdata()))

            out_ext = _PIL_FORMAT_TO_EXT[img_format]
            filename = f"{uuid.uuid4().hex}.{out_ext}"
            out_buf = BytesIO()

            save_kwargs = {"optimize": True}
            if img_format in ("JPEG", "WEBP"):
                save_kwargs["quality"] = 85
            pixel_clean.save(out_buf, format=img_format, **save_kwargs)
            cleaned_bytes = out_buf.getvalue()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        if isinstance(exc, ValueError):
            raise
        raise ValueError("Uploaded file is not a valid JPG, PNG, or WEBP image.") from exc

    active_token = (
        blob_token if blob_token is not None else os.environ.get("BLOB_READ_WRITE_TOKEN", "")
    ).strip()
    if active_token:
        try:
            from vercel.blob import sync as vercel_blob_sync

            # Ensure Vercel Blob client picks up configured token if set only on Flask config.
            if not os.environ.get("BLOB_READ_WRITE_TOKEN"):
                os.environ["BLOB_READ_WRITE_TOKEN"] = active_token
            uploaded = vercel_blob_sync.put_blob(
                f"items/{filename}",
                cleaned_bytes,
                access="public",
                content_length=len(cleaned_bytes),
                content_type=_PIL_FORMAT_TO_MIME[img_format],
                add_random_suffix=False,
            )
            return uploaded.url
        except Exception as exc:
            raise ValueError("Could not store uploaded photo in cloud storage. Please try again.") from exc

    try:
        os.makedirs(upload_folder, exist_ok=True)
        out_path = os.path.join(upload_folder, filename)
        with open(out_path, "wb") as fh:
            fh.write(cleaned_bytes)
        return filename
    except OSError as exc:
        raise ValueError("Could not save uploaded photo on server storage.") from exc


def delete_uploaded_file(upload_folder, filename, blob_token=None):
    """Safely remove an uploaded image from Vercel Blob or local static/uploads."""
    if not filename:
        return
    if filename.startswith(("http://", "https://")):
        active_token = (
            blob_token if blob_token is not None else os.environ.get("BLOB_READ_WRITE_TOKEN", "")
        ).strip()
        if active_token:
            try:
                from vercel.blob import sync as vercel_blob_sync

                if not os.environ.get("BLOB_READ_WRITE_TOKEN"):
                    os.environ["BLOB_READ_WRITE_TOKEN"] = active_token
                vercel_blob_sync.delete_blob(filename)
            except Exception:
                pass
        return

    safe_name = os.path.basename(filename)
    if not safe_name:
        return
    target_path = os.path.join(upload_folder, safe_name)
    if os.path.isfile(target_path):
        try:
            os.remove(target_path)
        except OSError:
            pass


# Default Mangaluru map centre and common approximate area presets (rounded to 2 decimals).
MANGALURU_DEFAULT_LAT = 12.90
MANGALURU_DEFAULT_LNG = 74.85
MANGALURU_AREA_PRESETS = [
    {"label": "Kottara Chowki", "lat": "12.91", "lng": "74.83"},
    {"label": "Kavoor", "lat": "12.93", "lng": "74.86"},
    {"label": "Kadri", "lat": "12.89", "lng": "74.85"},
    {"label": "Bejai", "lat": "12.89", "lng": "74.85"},
    {"label": "Lalbagh", "lat": "12.88", "lng": "74.84"},
    {"label": "Surathkal", "lat": "12.97", "lng": "74.78"},
]


def round_coord(value):
    """
    Round a latitude or longitude value to 6 decimal places as a Decimal.
    """
    if value is None or str(value).strip() == "":
        return None
    dec = Decimal(str(value).strip())
    return dec.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


# India Standard Time (UTC+05:30) has no daylight saving changes.
_FALLBACK_IST = timezone(timedelta(hours=5, minutes=30))


def get_ist_timezone():
    """Return the Asia/Kolkata timezone object, falling back cleanly if tzdata is absent."""
    if ZoneInfo is not None:
        try:
            return ZoneInfo("Asia/Kolkata")
        except ZoneInfoNotFoundError:
            return _FALLBACK_IST
    return _FALLBACK_IST


def _group_indian_digits(digits):
    """
    Format an integer digit string with Indian grouping (e.g. 125000 -> 1,25,000).
    """
    if len(digits) <= 3:
        return digits
    last_three = digits[-3:]
    rest = digits[:-3]
    groups = []
    while len(rest) > 2:
        groups.append(rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.append(rest)
    groups.reverse()
    return ",".join(groups) + "," + last_three


def format_inr(amount):
    """
    Format a rupee amount with the ₹ symbol and Indian digit grouping.
    Example: 1500 -> ₹1,500; 125000 -> ₹1,25,000.
    """
    if amount is None or amount == "":
        return "₹0"
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        return "₹0"

    sign = "-" if value < 0 else ""
    value = abs(value)

    if value == value.to_integral_value():
        integer_part = str(int(value))
        return f"{sign}₹{_group_indian_digits(integer_part)}"

    rounded = f"{value:.2f}"
    integer_part, decimal_part = rounded.split(".")
    return f"{sign}₹{_group_indian_digits(integer_part)}.{decimal_part}"


def to_ist(dt):
    """
    Convert a UTC datetime (naive or timezone-aware) into Asia/Kolkata (IST).
    Dates are stored as UTC and displayed in IST.
    """
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(get_ist_timezone())


def format_date_ist(dt):
    """Format a date or datetime as '12 Dec 2026' in IST."""
    if dt is None:
        return ""
    if isinstance(dt, datetime):
        local_dt = to_ist(dt)
        return local_dt.strftime("%d %b %Y").lstrip("0")
    return dt.strftime("%d %b %Y").lstrip("0")


def format_datetime_ist(dt):
    """Format a datetime as '12 Dec 2026, 09:30 pm IST'."""
    if dt is None:
        return ""
    local_dt = to_ist(dt)
    day = local_dt.strftime("%d").lstrip("0")
    rest = local_dt.strftime("%b %Y, %I:%M %p").replace("AM", "am").replace("PM", "pm")
    return f"{day} {rest} IST"


def format_distance_km(distance_km):
    """Format a distance in kilometres as 'approx. 1.4 km' (never exact coordinates)."""
    if distance_km is None:
        return ""
    return f"approx. {float(distance_km):.1f} km"


def haversine_km(lat1, lng1, lat2, lng2):
    """
    Calculate great-circle distance in kilometres between two points using the
    Haversine formula.
    """
    radius_earth_km = 6371.0
    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))
    d_phi = math.radians(float(lat2) - float(lat1))
    d_lambda = math.radians(float(lng2) - float(lng1))

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(d_lambda / 2) ** 2)
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return radius_earth_km * c


def bounding_box(lat, lng, radius_km):
    """
    Compute a SQL-friendly latitude/longitude bounding box around (lat, lng)
    with a small 0.02-degree cushion to cover boundary rounding.
    """
    lat_f = float(lat)
    lng_f = float(lng)
    radius_f = float(radius_km)

    lat_delta = (radius_f / 111.045) + 0.02
    cos_lat = max(0.01, math.cos(math.radians(lat_f)))
    lng_delta = (radius_f / (111.321 * cos_lat)) + 0.02

    return (
        Decimal(str(round(lat_f - lat_delta, 6))),
        Decimal(str(round(lat_f + lat_delta, 6))),
        Decimal(str(round(lng_f - lng_delta, 6))),
        Decimal(str(round(lng_f + lng_delta, 6))),
    )


class SimplePagination:
    """Lightweight pagination object compatible with templates/_macros.html."""

    def __init__(self, items, page, per_page, total):
        self.items = items
        self.page = page
        self.per_page = per_page
        self.total = total
        self.pages = max(1, math.ceil(total / per_page)) if total else 0
        self.has_prev = page > 1
        self.has_next = page < self.pages
        self.prev_num = page - 1 if self.has_prev else None
        self.next_num = page + 1 if self.has_next else None


_INDIAN_10_DIGIT_RE = re.compile(r"^\d{10}$")


def user_has_phone(user):
    """Return True if an authenticated user already has a phone number saved in profile."""
    return bool(user and getattr(user, "is_authenticated", False) and (user.phone or "").strip())


def parse_indian_mobile_digits(raw_digits):
    """
    Validate an exact 10-digit Indian mobile input paired with fixed +91 country code.
    Returns (formatted_phone, error_message).
    """
    digits = (raw_digits or "").strip()
    if not _INDIAN_10_DIGIT_RE.fullmatch(digits):
        return None, "Enter an exact 10-digit mobile number after +91."
    return f"+91 {digits}", None


def paginate_list(records, page, per_page=12):
    """Slice an in-memory sequence cleanly into a SimplePagination object."""
    total = len(records)
    total_pages = max(1, math.ceil(total / per_page)) if total else 1
    safe_page = max(1, min(page, total_pages))
    start = (safe_page - 1) * per_page
    end = start + per_page
    return SimplePagination(records[start:end], safe_page, per_page, total)
