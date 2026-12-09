"""
Formatting and shared helper functions for SWAPSPACE templates and routes.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

try:
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
except ImportError:  # pragma: no cover - Python 3.11+ includes zoneinfo
    ZoneInfo = None
    ZoneInfoNotFoundError = Exception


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
    Round a latitude or longitude value to 2 decimal places as a Decimal.
    Rounding keeps approximate neighbourhoods usable without storing exact addresses.
    """
    if value is None or str(value).strip() == "":
        return None
    dec = Decimal(str(value).strip())
    return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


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
