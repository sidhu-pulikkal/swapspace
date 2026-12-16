"""
All-India State/UT, District, Pincode, and Coordinate Estimation helpers for SWAPSPACE.

Reads structured State/UT and District pairs directly from `india_districts.csv` in
the project root (`sl_no, state_ut, state_ut_code, type, district`, UTF-8) and provides:
- Unique ordered list of Indian States and Union Territories
- State-filtered district validation and lookup
- 6-digit Indian pincode validation
- Approximate coordinate estimation from entered address details when a user does
  not drop a manual pin on the map (OpenStreetMap Nominatim with built-in Indian
  State/UT and PIN-prefix fallback so offline or rate-limited environments still work).
"""

import csv
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
import os
import re

import requests

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INDIA_DISTRICTS_CSV = os.path.join(BASE_DIR, "india_districts.csv")

DEFAULT_INDIA_LAT = 20.5937
DEFAULT_INDIA_LNG = 78.9629

# Valid 6-digit Indian PIN codes start from 1 through 8 (or 1-9 conservatively).
PINCODE_PATTERN = re.compile(r"^[1-9][0-9]{5}$")

# Bounding box covering the Republic of India to discard ambiguous foreign geocode hits.
_INDIA_MIN_LAT = 6.0
_INDIA_MAX_LAT = 37.6
_INDIA_MIN_LNG = 68.0
_INDIA_MAX_LNG = 97.6

# Representative fallback coordinates for all 36 Indian States and Union Territories.
_STATE_CENTROIDS = {
    "Andaman and Nicobar Islands": (11.6234, 92.7265),
    "Andhra Pradesh": (15.9129, 79.7400),
    "Arunachal Pradesh": (27.1004, 93.6167),
    "Assam": (26.1445, 91.7362),
    "Bihar": (25.5941, 85.1376),
    "Chandigarh": (30.7333, 76.7794),
    "Chhattisgarh": (21.2514, 81.6296),
    "Dadra and Nagar Haveli and Daman and Diu": (20.3974, 72.8328),
    "Delhi": (28.6139, 77.2090),
    "Goa": (15.4909, 73.8278),
    "Gujarat": (23.0225, 72.5714),
    "Haryana": (28.4595, 77.0266),
    "Himachal Pradesh": (31.1048, 77.1734),
    "Jammu and Kashmir": (34.0837, 74.7973),
    "Jharkhand": (23.3441, 85.3096),
    "Karnataka": (12.9716, 77.5946),
    "Kerala": (9.9312, 76.2673),
    "Ladakh": (34.1526, 77.5771),
    "Lakshadweep": (10.5667, 72.6417),
    "Madhya Pradesh": (23.2599, 77.4126),
    "Maharashtra": (19.0760, 72.8777),
    "Manipur": (24.8170, 93.9368),
    "Meghalaya": (25.5788, 91.8933),
    "Mizoram": (23.7271, 92.7176),
    "Nagaland": (25.6751, 94.1086),
    "Odisha": (20.2961, 85.8245),
    "Puducherry": (11.9416, 79.8083),
    "Punjab": (30.9010, 75.8573),
    "Rajasthan": (26.9124, 75.7873),
    "Sikkim": (27.3389, 88.6065),
    "Tamil Nadu": (13.0827, 80.2707),
    "Telangana": (17.3850, 78.4867),
    "Tripura": (23.8315, 91.2868),
    "Uttar Pradesh": (26.8467, 80.9462),
    "Uttarakhand": (30.3165, 78.0322),
    "West Bengal": (22.5726, 88.3639),
}

# Offline fallback regional centres keyed by 2-digit Indian Postal PIN prefix.
_PIN_PREFIX2_CENTROIDS = {
    "11": (28.6139, 77.2090),  # Delhi
    "12": (28.4595, 77.0266),  # South Haryana / Gurugram-Faridabad
    "13": (30.3782, 76.7767),  # Ambala / Karnal / Panchkula
    "14": (30.9010, 75.8573),  # Ludhiana / Amritsar
    "15": (30.2110, 74.9455),  # Bathinda / Ferozepur
    "16": (30.7333, 76.7794),  # Chandigarh / Mohali
    "17": (31.1048, 77.1734),  # Himachal Pradesh
    "18": (32.7266, 74.8570),  # Jammu
    "19": (34.0837, 74.7973),  # Srinagar / Ladakh
    "20": (28.5355, 77.3910),  # Noida / Agra / Aligarh / Kanpur region
    "21": (25.4358, 81.8463),  # Prayagraj
    "22": (26.8467, 80.9462),  # Lucknow / Ayodhya
    "23": (25.3176, 82.9739),  # Varanasi / Mirzapur
    "24": (28.9845, 77.7064),  # Meerut / Bareilly / Dehradun belt
    "25": (29.4727, 77.7085),  # Muzaffarnagar / Saharanpur
    "26": (29.2183, 79.5130),  # Haldwani / Kumaon / Gorakhpur
    "27": (26.7606, 83.3732),  # Gorakhpur / Basti
    "28": (27.1767, 78.0081),  # Agra / Jhansi
    "30": (26.9124, 75.7873),  # Jaipur / Ajmer
    "31": (24.5854, 73.7125),  # Udaipur / Kota
    "32": (25.2138, 75.8648),  # Kota / Bharatpur
    "33": (28.0229, 73.3119),  # Bikaner / Sikar
    "34": (26.2389, 73.0243),  # Jodhpur / Barmer
    "36": (22.3039, 70.8022),  # Rajkot / Saurashtra
    "37": (23.2420, 69.6669),  # Bhuj / Kutch
    "38": (23.0225, 72.5714),  # Ahmedabad / Gandhinagar
    "39": (21.1702, 72.8311),  # Surat / Vadodara
    "40": (19.0760, 72.8777),  # Mumbai / Thane / Goa-Konkan belt
    "41": (18.5204, 73.8567),  # Pune / Satara / Kolhapur
    "42": (19.9975, 73.7898),  # Nashik / Jalgaon
    "43": (19.8762, 75.3433),  # Chhatrapati Sambhajinagar / Latur
    "44": (21.1458, 79.0882),  # Nagpur / Amravati
    "45": (22.7196, 75.8577),  # Indore / Ujjain
    "46": (23.2599, 77.4126),  # Bhopal
    "47": (26.2183, 78.1828),  # Gwalior
    "48": (23.1815, 79.9864),  # Jabalpur / Rewa
    "49": (21.2514, 81.6296),  # Raipur / Bilaspur
    "50": (17.3850, 78.4867),  # Hyderabad / Warangal
    "51": (14.6819, 77.6006),  # Anantapur / Tirupati / Kurnool
    "52": (16.5062, 80.6480),  # Vijayawada / Guntur
    "53": (17.6868, 83.2185),  # Visakhapatnam / Rajahmundry
    "56": (12.9716, 77.5946),  # Bengaluru / Tumakuru / Kolar
    "57": (12.2958, 76.6394),  # Mysuru / Coastal Karnataka / Shivamogga
    "58": (15.3647, 75.1240),  # Hubballi / Belagavi / Kalaburagi
    "59": (15.8497, 74.4977),  # Belagavi / Vijayapura
    "60": (13.0827, 80.2707),  # Chennai / Vellore / Puducherry
    "61": (10.7905, 78.7047),  # Tiruchirappalli / Thanjavur
    "62": (9.9252, 78.1198),   # Madurai / Tirunelveli
    "63": (11.6643, 78.1460),  # Salem / Erode
    "64": (11.0168, 76.9558),  # Coimbatore
    "67": (11.2588, 75.7804),  # Kozhikode / Palakkad / Malappuram
    "68": (9.9312, 76.2673),   # Kochi / Thrissur / Kottayam
    "69": (8.5241, 76.9366),   # Thiruvananthapuram / Kollam
    "70": (22.5726, 88.3639),  # Kolkata / Howrah
    "71": (23.2324, 87.8615),  # Bardhaman / Hooghly
    "72": (22.4257, 87.3199),  # Medinipur / Purulia
    "73": (26.7271, 88.3953),  # Siliguri / Darjeeling / Malda
    "74": (22.9868, 88.4345),  # Nadia / North 24 Parganas / Andaman
    "75": (20.2961, 85.8245),  # Bhubaneswar / Cuttack / Puri
    "76": (19.3150, 84.7941),  # Berhampur / Sambalpur / Koraput
    "77": (22.2604, 84.8536),  # Rourkela / Keonjhar
    "78": (26.1445, 91.7362),  # Guwahati / Assam
    "79": (25.5788, 91.8933),  # Meghalaya / NE States
    "80": (25.5941, 85.1376),  # Patna
    "81": (25.2425, 86.9842),  # Bhagalpur / Munger
    "82": (24.7914, 85.0002),  # Gaya / Dhanbad
    "83": (23.3441, 85.3096),  # Ranchi / Jamshedpur
    "84": (26.1197, 85.3910),  # Muzaffarpur / Darbhanga
    "85": (25.7771, 87.4753),  # Purnia / Saharsa
}


@lru_cache(maxsize=1)
def _load_districts_index():
    """
    Parse `india_districts.csv` once per process and build lookup structures:
    - sorted unique list of state_ut strings
    - mapping {state_ut: [sorted unique districts]}
    """
    if not os.path.isfile(INDIA_DISTRICTS_CSV):
        raise FileNotFoundError(
            f"india_districts.csv is missing at {INDIA_DISTRICTS_CSV}."
        )

    states_map = {}
    state_meta = {}
    with open(INDIA_DISTRICTS_CSV, mode="r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            state_ut = (row.get("state_ut") or "").strip()
            district = (row.get("district") or "").strip()
            state_type = (row.get("type") or "").strip()
            state_code = (row.get("state_ut_code") or "").strip()
            if not state_ut or not district:
                continue
            states_map.setdefault(state_ut, set()).add(district)
            if state_ut not in state_meta:
                state_meta[state_ut] = {"type": state_type, "code": state_code}

    sorted_states = tuple(sorted(states_map.keys()))
    sorted_districts_by_state = {
        st: sorted(districts) for st, districts in states_map.items()
    }
    return sorted_states, sorted_districts_by_state, state_meta


def get_india_states():
    """Return all unique State and Union Territory names from india_districts.csv."""
    states, _, _ = _load_districts_index()
    return list(states)


def get_districts_for_state(state_ut):
    """Return sorted districts belonging strictly to the chosen State/UT."""
    cleaned = (state_ut or "").strip()
    _, by_state, _ = _load_districts_index()
    return list(by_state.get(cleaned, ()))


def get_state_districts_map():
    """Return dict mapping each State/UT to its sorted district list."""
    _, by_state, _ = _load_districts_index()
    return by_state


def is_valid_state(state_ut):
    """Return True if state_ut matches an official entry in india_districts.csv."""
    cleaned = (state_ut or "").strip()
    _, by_state, _ = _load_districts_index()
    return cleaned in by_state


def is_valid_state_district(state_ut, district):
    """Return True iff both state_ut is valid and district belongs to that state_ut."""
    cleaned_state = (state_ut or "").strip()
    cleaned_dist = (district or "").strip()
    if not cleaned_state or not cleaned_dist:
        return False
    _, by_state, _ = _load_districts_index()
    return cleaned_dist in by_state.get(cleaned_state, ())


def validate_pincode_str(raw_pincode):
    """Return cleaned 6-digit pincode string or (None, error_message)."""
    cleaned = (raw_pincode or "").strip()
    if not PINCODE_PATTERN.match(cleaned):
        return None, "Enter a valid 6-digit Indian pincode."
    return cleaned, None


def _round_six(value):
    return Decimal(str(value)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)


def _in_india_bounds(lat, lng):
    return (
        _INDIA_MIN_LAT <= lat <= _INDIA_MAX_LAT
        and _INDIA_MIN_LNG <= lng <= _INDIA_MAX_LNG
    )


@lru_cache(maxsize=256)
def _nominatim_lookup(query_text):
    """Query OpenStreetMap Nominatim restricted to India; return (lat, lng) or None."""
    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": query_text,
                "countrycodes": "in",
                "format": "jsonv2",
                "limit": 1,
            },
            headers={
                "User-Agent": "SWAPSPACE-Community-Sharing/1.0",
                "Accept": "application/json",
            },
            timeout=3.5,
        )
        if resp.status_code != 200:
            return None
        hits = resp.json()
        if not hits:
            return None
        lat = float(hits[0]["lat"])
        lng = float(hits[0]["lon"])
        if not _in_india_bounds(lat, lng):
            return None
        return lat, lng
    except Exception:
        return None


def estimate_indian_coordinates(
    state_ut="",
    district="",
    locality="",
    pincode="",
    street="",
    *,
    allow_external=True,
):
    """
    Estimate approximate (latitude, longitude) inside India from structured address details.
    Uses Nominatim when online/allowed, falling back smoothly to built-in Indian PIN-prefix
    and State/UT centroids so estimation always succeeds even offline.
    """
    clean_state = (state_ut or "").strip()
    clean_dist = (district or "").strip()
    clean_loc = (locality or "").strip()
    clean_street = (street or "").strip()
    clean_pin = (pincode or "").strip()

    if allow_external and any((clean_pin, clean_loc, clean_dist, clean_state)):
        queries = []
        if clean_loc and clean_dist and clean_state:
            queries.append(f"{clean_loc}, {clean_dist}, {clean_state}, India")
        if clean_pin and clean_state:
            queries.append(f"{clean_pin}, {clean_state}, India")
        elif clean_pin:
            queries.append(f"{clean_pin}, India")
        if clean_street and clean_dist and clean_state:
            queries.append(f"{clean_street}, {clean_dist}, {clean_state}, India")
        if clean_dist and clean_state:
            queries.append(f"{clean_dist}, {clean_state}, India")
        elif clean_state:
            queries.append(f"{clean_state}, India")

        for q_text in queries:
            hit = _nominatim_lookup(q_text)
            if hit is not None:
                lat_val, lng_val = hit
                return _round_six(lat_val), _round_six(lng_val), "address"

    # Built-in offline fallback: prefer 2-digit Indian PIN region centre, then State/UT centroid.
    if len(clean_pin) >= 2 and clean_pin[:2] in _PIN_PREFIX2_CENTROIDS:
        lat_val, lng_val = _PIN_PREFIX2_CENTROIDS[clean_pin[:2]]
        return _round_six(lat_val), _round_six(lng_val), "pincode_region"

    if clean_state in _STATE_CENTROIDS:
        lat_val, lng_val = _STATE_CENTROIDS[clean_state]
        return _round_six(lat_val), _round_six(lng_val), "state_centre"

    return _round_six(DEFAULT_INDIA_LAT), _round_six(DEFAULT_INDIA_LNG), "india_centre"


def state_select_choices():
    """Return SelectField choice pairs beginning with a blank prompt."""
    return [("", "Select State / UT")] + [(st, st) for st in get_india_states()]


def sync_district_choices(form):
    """Populate District SelectField options matching the form's currently selected State/UT."""
    selected_state = (form.state_ut.data or "").strip()
    if is_valid_state(selected_state):
        form.district.choices = [("", "Select district")] + [
            (dist, dist) for dist in get_districts_for_state(selected_state)
        ]
    else:
        form.district.choices = [("", "Select State / UT first")]


def validate_indian_address_form(form, *, area_field_name, required=True):
    """
    Validate State/UT, District (strictly matching State/UT), House/Flat, Street,
    Area/Locality, optional Landmark, 6-digit Pincode, and optional Lat/Lng pairs.
    Returns True when all checked address fields are valid.
    """
    ok = True
    state_val = (form.state_ut.data or "").strip()
    dist_val = (form.district.data or "").strip()
    house_val = (form.house_flat.data or "").strip()
    street_val = (form.street.data or "").strip()
    area_field = getattr(form, area_field_name)
    area_val = (area_field.data or "").strip()
    landmark_val = (form.landmark.data or "").strip()
    pin_val = (form.pincode.data or "").strip()

    if required or any((state_val, dist_val)):
        if not state_val:
            form.state_ut.errors.append("Select a State or Union Territory.")
            ok = False
        elif not is_valid_state(state_val):
            form.state_ut.errors.append("Select a valid State or Union Territory.")
            ok = False
        else:
            if not dist_val:
                form.district.errors.append("Select a district.")
                ok = False
            elif not is_valid_state_district(state_val, dist_val):
                form.district.errors.append(
                    f"Select a valid district in {state_val}."
                )
                ok = False

    if required:
        if len(house_val) < 1 or len(house_val) > 120:
            form.house_flat.errors.append("Enter house, flat, or building number (1 to 120 characters).")
            ok = False
        if len(street_val) < 2 or len(street_val) > 120:
            form.street.errors.append("Enter street or road name (2 to 120 characters).")
            ok = False
        if len(area_val) < 2 or len(area_val) > 120:
            area_field.errors.append("Enter area or locality name (2 to 120 characters).")
            ok = False
        if not pin_val:
            form.pincode.errors.append("Enter a 6-digit pincode.")
            ok = False
        else:
            _, pin_err = validate_pincode_str(pin_val)
            if pin_err:
                form.pincode.errors.append(pin_err)
                ok = False
    else:
        if house_val and len(house_val) > 120:
            form.house_flat.errors.append("House or flat number must be 120 characters or fewer.")
            ok = False
        if street_val and (len(street_val) < 2 or len(street_val) > 120):
            form.street.errors.append("Street must be between 2 and 120 characters.")
            ok = False
        if area_val and len(area_val) > 120:
            area_field.errors.append("Area or locality must be 120 characters or fewer.")
            ok = False
        if pin_val:
            _, pin_err = validate_pincode_str(pin_val)
            if pin_err:
                form.pincode.errors.append(pin_err)
                ok = False

    if landmark_val and len(landmark_val) > 120:
        form.landmark.errors.append("Landmark must be 120 characters or fewer.")
        ok = False

    lat_raw = (form.latitude.data or "").strip()
    lng_raw = (form.longitude.data or "").strip()
    if bool(lat_raw) != bool(lng_raw):
        form.latitude.errors.append(
            "Enter both latitude and longitude when setting coordinates manually, or leave both blank to estimate automatically."
        )
        ok = False
    elif lat_raw and lng_raw:
        try:
            lat_f = float(lat_raw)
        except ValueError:
            form.latitude.errors.append("Latitude must be a valid number.")
            ok = False
            lat_f = None
        if lat_f is not None and (lat_f < -90 or lat_f > 90):
            form.latitude.errors.append("Latitude must be between -90 and 90.")
            ok = False

        try:
            lng_f = float(lng_raw)
        except ValueError:
            form.longitude.errors.append("Longitude must be a valid number.")
            ok = False
            lng_f = None
        if lng_f is not None and (lng_f < -180 or lng_f > 180):
            form.longitude.errors.append("Longitude must be between -180 and 180.")
            ok = False

    return ok


def resolve_or_estimate_coordinates(
    raw_lat,
    raw_lng,
    *,
    state_ut="",
    district="",
    locality="",
    pincode="",
    street="",
    allow_external=True,
    require_result=True,
):
    """
    Return rounded 6-decimal (latitude, longitude) Decimal pair from manual pin inputs,
    or estimate from entered Indian address details when left unset.
    """
    lat_text = (raw_lat or "").strip()
    lng_text = (raw_lng or "").strip()
    if lat_text and lng_text:
        return _round_six(lat_text), _round_six(lng_text), False

    has_address_hint = any((state_ut, district, locality, pincode, street))
    if not has_address_hint and not require_result:
        return None, None, False

    est_lat, est_lng, _src = estimate_indian_coordinates(
        state_ut=state_ut,
        district=district,
        locality=locality,
        pincode=pincode,
        street=street,
        allow_external=allow_external,
    )
    return est_lat, est_lng, True

