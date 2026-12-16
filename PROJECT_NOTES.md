# SWAPSPACE — Project Notes

This log tracks the beginner glossary, build status, technical decisions, files changed, and verification results across each milestone.

## Plain-English Glossary (First Appearances)
- **Virtual environment (`.venv`)**: An isolated folder inside your project that holds its own Python packages so one project's libraries never clash with another's.
- **Web framework (`Flask`)**: A toolkit of pre-written Python code that handles web addresses (URLs), forms, and HTML pages so you do not have to write a web server from scratch.
- **Application factory (`create_app`)**: A Python function that builds and configures the Flask app on demand instead of creating it globally at import time.
- **Blueprint**: A way to group related Flask routes (for example, home pages vs. account pages) into separate, tidy Python files.
- **Environment variable (`.env`)**: A configuration value (such as a secret key or database address) stored outside source code so sensitive data is never shared or committed to Git.
- **CSRF token (Cross-Site Request Forgery token)**: A hidden random check code added to POST forms so malicious external websites cannot submit actions on your behalf.
- **Template engine (`Jinja2`)**: A system that inserts Python data safely into HTML files and lets pages share a common layout (`base.html`).
- **CSS custom property**: A reusable named variable in CSS (such as `--color-primary`) so colours and spacing stay consistent across every page.
- **Responsive layout**: Page styling that automatically adjusts cleanly from narrow phone screens (`360px`) to wide desktop monitors (`1280px`) without sideways scrolling.
- **HTTP-only cookie**: A browser session cookie that JavaScript cannot read, protecting login sessions from script-based theft.
- **ORM (Object-Relational Mapper)**: A Python layer (`Flask-SQLAlchemy`) that represents database tables as Python classes so queries stay safe from SQL injection.
- **Foreign key**: A column in one table (such as `items.owner_id`) that points to the primary key `id` of a row in another table (`users.id`).
- **Unique constraint**: A database rule ensuring two rows cannot share the same value (for example, duplicate `users.email` or duplicate reviews by the same user on one request).
- **Database index**: A quick-lookup structure on a column (such as `items.status`) so searches stay fast without scanning every row.
- **Database schema**: The blueprint of all tables, columns, relationships, constraints, and indexes in your database.
- **Password hashing**: Turning a plain-text password into an irreversible scrambled code (`generate_password_hash`) before saving it, so nobody can read real passwords from the database.
- **User session**: A temporary signed cookie that remembers which user is logged in across page visits until they log out or their account is suspended.
- **Open redirect**: A security flaw where a tampered `?next=` query parameter sends a user off-site after login; we block external URLs so redirects only stay on SWAPSPACE.
- **Server-side validation**: Checking every form field in Python (`WTForms`) on the server before saving, rather than trusting browser checks alone.
- **Leaflet**: A lightweight open-source JavaScript library for displaying interactive maps using OpenStreetMap tiles.
- **Coordinates (latitude & longitude)**: Numeric north/south and east/west map positions, rounded here to 2 decimal places (`approx. 1.1 km` grid) so exact home addresses are never stored.
- **SRI (Subresource Integrity)**: A security hash (`integrity="sha256-..."`) on external CSS/JS CDN links so the browser rejects the file if it was tampered with.
- **Soft delete**: Marking an item's `status` as `"removed"` instead of deleting the database row so past borrow requests and reviews stay intact.
- **EXIF metadata**: Hidden camera details (such as GPS location and device model) embedded inside photo files; we strip them by re-saving pixel data cleanly in Pillow.
- **Haversine formula**: A trigonometry equation that computes the approximate surface distance in kilometres between two rounded latitude/longitude points.
- **Bounding box**: A fast rectangle (`min/max` latitude and longitude) check in SQL that narrows nearby items before Python calculates exact Haversine distances.
- **Pagination**: Splitting long lists of results into pages (`12` items per page on Browse) so pages load quickly.
- **Error handler (`403`, `404`, `500`)**: Custom Flask pages shown when access is denied (`403`), a page is missing (`404`), or a server crash occurs (`500`), hiding technical tracebacks from users.
- **Context processor**: A small Flask hook (`@app.context_processor`) that automatically passes shared data (like unread notification counts) to every HTML template.
- **Overlap check**: Verifying that requested `start_date` and `end_date` do not collide with any existing approved or handed-over booking (`existing.start <= new.end` and `existing.end >= new.start`).

---

## Build Status
- **Current milestone:** Milestone 12 — Design QA pass (MVP Complete)
- **Completed:** Milestones 0–12 (All milestones implemented, verified in automated tests and browser QA across `360px`, `768px`, and `1280px` widths using a local SQLite test database)
- **Next step:** Local MySQL 8 setup (`init_db.py`, optional `seed_demo.py`, `python app.py`) by student on Windows 11

---

## Milestone 0: Skeleton and Design System

### Technical Decisions
- **Project folder created cleanly:** Created `D:\studies\swapspace` with the exact Milestone 0 structure.
- **Configuration & Secret Safety:** `config.py` loads `.env` using `python-dotenv`, raises a clear error if `SECRET_KEY` is missing or shorter than 32 characters, or if `DATABASE_URL` is missing, sets `SESSION_COOKIE_HTTPONLY = True` and `SESSION_COOKIE_SAMESITE = "Lax"`, and enables debug mode only when `FLASK_DEBUG=1` and `APP_ENV != "production"`.
- **Design System & Restraint:** Replaced generic starter patterns with a restrained ink-blue (`#1F4E8C`) and neutral light-grey (`#F6F7F9`) palette, WCAG AA >= 4.5:1 text contrast (using `#356E7B` when slate-teal appears as text on `#F6F7F9`), `28px`/`24px` `h1` scale, warning-token prototype banner (`#8A5A00` on `#FFF3D6`), clean flash messages without coloured left borders, no greyed-out placeholder buttons, and plain numbered `"How it works"` steps instead of three identical cards.
- **Reusable Templates:** Built `templates/_icons.html` (exact inline Lucide SVGs at `20px`, `stroke-width="2"`) and `templates/_macros.html` (`status_badge`, `form_field`, `flash_messages`, `item_tile`, `pagination`, `empty_state`).
- **Locale Helpers:** Added Indian rupee grouping (`inr`), `12 Dec 2026` IST date formatting (`date_ist`, `datetime_ist`), and `approx. X.X km` distance formatting (`distance_km`) in `utils.py`.

### Files Created
- `AGENTS.md`, `DESIGN.md`, `PROJECT_NOTES.md`
- `requirements.txt`, `.env.example`, `.gitignore`
- `config.py`, `extensions.py`, `utils.py`, `app.py`
- `routes/__init__.py`, `routes/main.py`
- `templates/_icons.html`, `templates/_macros.html`, `templates/base.html`, `templates/home.html`
- `static/css/style.css`, `static/js/main.js`, `static/uploads/README.txt`

### Database Tables Added
- None in Milestone 0 (planned for Milestone 1).

### Known Issues / Notes
- `Browse` and `List an item` navigation links and hero buttons are intentionally hidden until Milestones 4 and 5 so there are no dead or greyed-out controls.
- Verified Milestone 0 checks (`config.py` secret/DB validation, `utils.py` Indian rupee/IST/distance formatting, and HTTP 200 responses for `/`, `style.css`, and `main.js`).
- Visually inspected rendered home page at `360px` and `1280px` (and checked layout measurements at `768px`) with zero console errors and zero horizontal overflow. Note: an unrelated existing `python app.py` process (`PID 2808`) was detected already listening on `127.0.0.1:5000`, so stop it before running `python app.py` on port `5000`.

---

## Milestone 1: Database

### Technical Decisions
- **All 8 ORM Models (`models.py`):** Defined `User`, `Item`, `ItemImage`, `BorrowRequest`, `Review`, `Report`, `AdminAction`, and `Notification` using Flask-SQLAlchemy without adding extra columns for design purposes.
- **Constraints & Indexes:** Added unique constraint on `users.email`, unique constraint `uq_reviews_request_reviewer` (`request_id`, `reviewer_id`), check constraint `ck_reviews_rating_range` (`1` to `5`), and indexes on `items.status`, `borrow_requests.item_id`, and `borrow_requests.status`.
- **Suspension & Privacy Safety:** Overrode `User.is_active` to return `not self.is_suspended` for Flask-Login integration, and ensured `__repr__()` never outputs email, phone, or password hashes.
- **Coordinate Precision:** Stored approximate latitude (`Numeric(5, 2)`) and longitude (`Numeric(6, 2)`) rounded to 2 decimals.
- **Initialisation Script (`init_db.py`):** Calls `db.create_all()` safely inside `app.app_context()` and catches connection errors without printing `DATABASE_URL` or passwords.

### MySQL Workbench SQL (Run Once)
```sql
CREATE DATABASE IF NOT EXISTS swapspace_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'swapspace_user'@'127.0.0.1'
  IDENTIFIED BY 'choose_a_strong_password_here';

GRANT ALL PRIVILEGES ON swapspace_db.* TO 'swapspace_user'@'127.0.0.1';

CREATE USER IF NOT EXISTS 'swapspace_user'@'localhost'
  IDENTIFIED BY 'choose_a_strong_password_here';

GRANT ALL PRIVILEGES ON swapspace_db.* TO 'swapspace_user'@'localhost';
FLUSH PRIVILEGES;
```

### Files Created or Changed
- `models.py`: Defined all 8 database tables, foreign keys, constraints, and indexes.
- `init_db.py`: Standalone database table creation script.
- `app.py`: Registered `models` inside `create_app()`, guarded upload folder creation on read-only filesystems, and defined top-level `app = create_app()` as the WSGI entrypoint.
- `PROJECT_NOTES.md`: Documented Milestone 1 decisions, Workbench SQL, and test results.

### Database Tables Added
- `users`, `items`, `item_images`, `borrow_requests`, `reviews`, `reports`, `admin_actions`, `notifications`

### Verification & Notes
- `test_m1.py` passed against an isolated SQLite `:memory:` test database and compiled MySQL 8 `CREATE TABLE` / `CREATE INDEX` DDL for all 8 tables (`200 OK` also confirmed on `/`).
- **Live MySQL `python init_db.py`: NOT RUN against MySQL 8** because MySQL 8 Server is not currently installed/running on `127.0.0.1:3306` in this environment. Running `python init_db.py` while MySQL is down cleanly exited with an error guide without leaking `DATABASE_URL` or passwords.

### Next Step
- Milestone 2: Accounts (register, login, logout, suspension check using `_macros.html` and inline validation errors).

---

## Milestone 2: Accounts

### Technical Decisions
- **User Session Loader (`extensions.py`):** Configured `login_manager.login_view = "auth.login"` and implemented `load_user(user_id)` using `db.session.get(User, parsed_id)`. Returns `None` if the user is missing or `is_suspended` is `True`, dropping suspended sessions automatically.
- **Auth Blueprint (`routes/auth.py`):** Added `/auth/register`, `/auth/login`, and POST-only `/auth/logout`. Emails are trimmed before validation, normalized to lowercase on lookup/storage, and passwords are hashed with Werkzeug (`generate_password_hash` / `check_password_hash`, minimum 8 characters).
- **Suspension & Redirect Safety:** Suspended accounts receive HTTP `403` and an alert refusing login without creating a session. Post-login `next` URLs are validated with `_is_safe_next_url()` to prevent open redirects.
- **Form Macros & Navigation:** Built `templates/auth/register.html` and `templates/auth/login.html` using `form_field` from `_macros.html` (preserving entered name/email and showing inline errors) and updated `templates/base.html` to show `Log in` / `Register` when signed out or the escaped user name plus CSRF-protected POST `Log out` when signed in.

### Files Created or Changed
- `extensions.py`: Implemented `load_user` with suspension check and `login_view`.
- `routes/auth.py`: Created `auth_bp`, `RegisterForm`, `LoginForm`, and auth routes.
- `app.py`: Registered `auth_bp`.
- `templates/auth/register.html`: Registration form page.
- `templates/auth/login.html`: Login form page.
- `templates/base.html`: Updated navbar for signed-out vs. signed-in states.
- `static/css/style.css`: Added auth panel, full-width button, signed-in nav styles, and fixed mobile `.nav-list` padding so drawer links align cleanly at the `16px` gutter.
- `PROJECT_NOTES.md`: Updated glossary, build status, and Milestone 2 summary.

### Database Tables Added
- None (uses `users` table from Milestone 1).

### Verification & Notes
- `test_m0.py`, `test_m1.py`, and `test_m2.py` passed (`Register`, `Login`, `Logout` POST+CSRF, lowercase duplicate email check, inline validation + preserved inputs, XSS escaping, open-redirect blocking, HTTP `403` suspension check, and active-session drop on suspension) using an isolated in-memory SQLite test database.
- Browser inspection across `360px`, `768px`, and `1280px` confirmed clean alignment, `44px` input/button heights, uniform thin alert borders without coloured left borders, fixed mobile drawer gutter alignment, and zero horizontal overflow against a temporary SQLite test server.
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306` in this environment.

### Next Step
- Milestone 3: Profiles (edit profile, map picker for approximate coordinates rounded to 2 decimals, public profile without email or phone).

---

## Milestone 3: Profiles

### Technical Decisions
- **Profile Blueprint (`routes/profile.py`):** Added `/profile/edit` (authenticated, edits only `current_user`) and `/profile/<id>` (public profile showing `name`, `area_label`, and `Member since` date in IST, returning `404` for missing or suspended users). Never renders `email` or `phone` on public profiles.
- **Approximate Coordinate Rounding (`utils.py`):** Added `round_coord()` to round `latitude` and `longitude` to 2 decimal places (`Decimal.quantize(Decimal("0.01"))`) on save, alongside Mangaluru neighbourhood defaults and presets (`Kottara Chowki`, `Kavoor`, `Kadri`, `Bejai`, `Lalbagh`, `Surathkal`).
- **Pinned Leaflet 1.9.4 Map Picker:** Loaded Leaflet `1.9.4` with SRI hashes and OpenStreetMap attribution exclusively on `templates/profile/edit.html`, displaying `"Shown as an approximate area, not an exact address."` and a clear text fallback plus Mangaluru preset buttons if offline or if tiles fail to load.

### Files Created or Changed
- `routes/profile.py`: Profile form validation, edit route, and public profile route.
- `templates/profile/edit.html`, `templates/profile/public.html`: Profile edit form with map picker and public profile view.
- `templates/_icons.html`: Added Lucide `map-pin` and `user` SVG icons.
- `templates/base.html`: Updated signed-in navbar to include a direct `Profile` link.
- `utils.py`, `app.py`, `static/js/main.js`, `static/css/style.css`, `PROJECT_NOTES.md`: Registered `profile_bp`, added shared `initLocationPicker` JS, coordinate rounding helpers, and responsive profile/map styles.

### Database Tables Added
- None (uses `users` table from Milestone 1).

### Verification & Notes
- `test_m0.py`, `test_m1.py`, `test_m2.py`, and `test_m3.py` passed against an isolated SQLite test database (including 2-decimal coordinate rounding, partial coordinate rejection, Leaflet isolation to `edit.html` only, `404` on suspended public profiles, and confirming email/phone never appear in `/profile/<id>` HTML).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 4: Items and uploads (create, edit, pause, soft delete, verified photo uploads up to 4 per item, My items).

---

## Milestone 4: Items and Uploads

### Technical Decisions
- **Items Blueprint (`routes/items.py`):** Added `/items/mine`, `/items/new`, `/items/<id>/edit`, `/items/<id>/toggle-status` (active/paused), `/items/<id>/remove` (soft delete), and `/items/<id>/images/<img_id>/delete`. Every edit/delete route enforces ownership or admin role (`HTTP 403` otherwise) and uses CSRF-protected POST forms.
- **Pillow Image Verification & Metadata Stripping (`utils.py`):** Verified uploads are genuine `jpg`, `jpeg`, `png`, or `webp` files up to 3 MB (`MAX_ITEM_PHOTOS = 4`), applied `ImageOps.exif_transpose()` for upright phone orientation, rebuilt a clean pixel-only image to strip EXIF/GPS metadata, and saved under random UUID filenames.
- **Shared Map Picker & Form UX:** Reused the Leaflet `1.9.4` location picker from Milestone 3 (pre-filling the user's saved profile neighbourhood/coordinates when creating a new listing), placed existing photo delete forms outside the main edit `<form>` to avoid nested HTML forms, and added `data-confirm` confirmation prompts in `main.js`.

### Files Created or Changed
- `routes/items.py`: Item validation, ownership checks, upload handling, and CRUD routes.
- `templates/items/form.html`, `templates/items/mine.html`: Create/edit item form with photo limits and My items dashboard.
- `templates/_icons.html`, `templates/base.html`, `templates/home.html`: Added `plus`, `pencil`, `trash-2` Lucide icons; added `List an item` and `My items` nav links when signed in; added `List an item` CTA on home.
- `utils.py`, `app.py`, `static/js/main.js`, `static/css/style.css`, `PROJECT_NOTES.md`: Added `save_verified_image`, `delete_uploaded_file`, registered `items_bp`, confirmation + mode toggle JS, and responsive item management styles.

### Database Tables Added
- None (uses `items` and `item_images` tables from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m4.py` passed against an isolated SQLite test database (paid price validation, fake `.jpg` rejection, >3 MB rejection, >4 photos rejection, EXIF GPS/camera metadata stripping check, random filenames, pause/resume, soft delete, and HTTP `403` ownership enforcement).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 5: Browse and search (keyword, category, free/paid, distance 1/2/5/10/25 km with SQL bounding box + Python Haversine, 12 per page pagination, home Recently listed).

---

## Milestone 5: Browse and Search

### Technical Decisions
- **Browse Route (`routes/items.py`):** Added `/items/browse` filtering strictly on `Item.status == "active"` and non-suspended owners. Supports keyword (`q`, escaping SQL `LIKE` wildcards), `category`, `mode` (`free`/`paid`), `near` area preset (or logged-in profile location), and `distance` (`1`, `2`, `5`, `10`, `25 km`).
- **Two-Stage Distance Search (`utils.py`):** First narrows candidates with a SQL latitude/longitude `bounding_box()` query (including a `0.02°` cushion for 2-decimal coordinate rounding), then computes exact `haversine_km()` distances in Python and formats only `"approx. X.X km"`—never exposing exact coordinates. Paginates at 12 items per page (`paginate_list`).
- **Home "Recently listed" (`routes/main.py`, `templates/home.html`):** Queries up to 6 recent active items from the database and displays real `item_tile` cards or an honest empty state, with primary CTA `"Browse nearby items"` and secondary `"List an item"`.
- **Responsive Filters & Macro Context:** Built a single-row desktop filter bar (`3x2` at tablet `768px`, collapsible `"Filters"` drawer on mobile `< 768px`) in `templates/items/browse.html`, and imported macros `with context` in `home.html` and `browse.html` so Jinja macros always resolve `current_app` cleanly.

### Files Created or Changed
- `routes/items.py`, `routes/main.py`, `utils.py`: Added `/items/browse`, Haversine/bounding-box/pagination helpers, and real home `recent_items` query.
- `templates/items/browse.html`, `templates/home.html`, `templates/base.html`, `templates/_icons.html`, `templates/_macros.html`: Added Browse page, `Browse` navbar link, `search` icon, `with context` macro imports, and home Recently listed section.
- `static/js/main.js`, `static/css/style.css`, `PROJECT_NOTES.md`: Added mobile filter toggle, responsive items grid (`4:3` image crops), and Milestone 5 documentation.

### Database Tables Added
- None (queries `items`, `item_images`, and `users` from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m5.py` verified against an isolated SQLite test database (pagination 12 per page, paused/removed/suspended exclusion, SQL wildcard escaping, bounding box + Haversine filtering, `approx. X.X km` display without exact coordinates, and real Home Recently listed rendering).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 6: Item detail page, report button, and custom `403`, `404`, and `500` error pages.

---

## Milestone 6: Item Detail, Report, and Error Pages

### Technical Decisions
- **Item Detail (`routes/items.py`, `templates/items/detail.html`):** Added `/items/<id>` displaying photo gallery (up to 4 photos with thumbnail switcher and broken-image fallback message), price/condition, `area_label` and `approx.` distance (when signed-in user has profile coordinates), owner link + trust label, description, readable upcoming unavailable booking dates (`approved` / `handed_over`), quiet `"Report this item"` secondary link, and a desktop sidebar panel (plus a mobile `"Request this item"` jump button). Hides paused/removed/suspended listings from non-owners (`404`).
- **Report Flow (`routes/items.py`, `templates/items/report.html`):** Added `/items/<id>/report` allowing logged-in non-owners to report an item with reason and optional details, blocking self-reports and duplicate open reports.
- **Custom Error Pages (`app.py`, `templates/errors/403.html`, `404.html`, `500.html`):** Registered clean `403`, `404`, and `500` handlers (`500` rolls back broken SQL sessions cleanly and never exposes stack traces).

### Files Created or Changed
- `routes/items.py`, `app.py`: Added `detail`, `report_item`, and `403`/`404`/`500` handlers.
- `templates/items/detail.html`, `templates/items/report.html`, `templates/errors/403.html`, `templates/errors/404.html`, `templates/errors/500.html`, `templates/_icons.html`: Added item detail, report form, error pages, `flag` and `arrow-left` Lucide icons.
- `static/js/main.js`, `static/css/style.css`, `PROJECT_NOTES.md`: Added gallery thumbnail switcher, image fallback handler, responsive detail/error layout, and Milestone 6 documentation.

### Database Tables Added
- None (uses `items`, `item_images`, `borrow_requests`, and `reports` from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m6.py` passed against an isolated SQLite test database (detail visibility rules, unavailable booking dates, `approx.` distance, report submission, duplicate open report blocking, and custom `403`, `404`, and `500` pages without tracebacks).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 7: Borrow requests and in-app notifications (date validation, borrower cancel, My requests, owner notification, unread count in navbar).

---

## Milestone 7: Borrow Requests and Notifications

### Technical Decisions
- **Borrow Blueprint (`routes/borrow.py`):** Added `BorrowRequestForm` (`start_date`, `end_date`, optional `message` up to 300 chars) enforcing IST `today` check (no past dates), `end_date >= start_date`, maximum 7 inclusive days, no self-borrowing (`403`), no overlap with `approved`/`handed_over` bookings, and no duplicate pending request by the same user for the same item.
- **Borrower Cancellation & Notifications:** Borrowers can cancel pending requests via CSRF-protected POST with confirmation; owners receive an in-app notification immediately on creation and cancellation. Added `/borrow/notifications` with unread text weight + `"Unread"` label (no pulsing dot), per-item and `"Mark all as read"` POST routes, and a navbar unread count via `@app.context_processor`.
- **Responsive Navigation & Tables:** Updated desktop nav breakpoint to `1024px` (`style.css` + `main.js`) so tablet (`768px`) keeps the clean Menu drawer without crowding, and added stacked mobile rows (`.responsive-table`) for `/borrow/my-requests` plus the plain 4-step progress list on `/borrow/requests/<id>`.

### Files Created or Changed
- `routes/borrow.py`, `routes/items.py`, `app.py`: Created `borrow_bp`, wired `BorrowRequestForm` into `items.detail`, registered `borrow_bp` and `inject_unread_notifications`.
- `templates/borrow/my_requests.html`, `templates/borrow/detail.html`, `templates/notifications/list.html`, `templates/items/detail.html`, `templates/base.html`, `templates/_icons.html`: Added My requests, request detail step progress, notifications list, navbar links (`My requests`, `Alerts (N)`), and `bell`/`calendar`/`check` Lucide icons.
- `static/js/main.js`, `static/css/style.css`, `PROJECT_NOTES.md`: Aligned `1024px` menu JS breakpoint, added responsive table, progress steps, notification list styles, and Milestone 7 notes.

### Database Tables Added
- None (uses `borrow_requests` and `notifications` from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m7.py` passed against an isolated SQLite test database (past-date/date-order/7-day/overlap/duplicate-pending validation, self-borrow `403`, stranger `403`, owner notification + navbar unread count `(1)`, mark read, and borrower cancel).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 8: Owner decisions (`Incoming requests`, approve/reject with optional reason, overlap re-check before approval, phone numbers visible only after approval).

---

## Milestone 8: Owner Decisions

### Technical Decisions
- **Incoming Requests (`routes/borrow.py`, `templates/borrow/incoming.html`):** Added `/borrow/incoming` displaying requests for items owned by `current_user`, with quick `My requests` / `Incoming` sub-tabs on both request pages.
- **Approve & Reject Routes:** Added CSRF-protected POST `/borrow/requests/<id>/approve` and `/reject` enforcing owner/admin authorisation (`HTTP 403` otherwise), optional `decision_reason` (max 300 chars), and borrower notifications.
- **Overlap Re-check Before Approval:** `approve_request()` re-runs `_dates_overlap()` (excluding `req.id`) before committing approval so a second overlapping pending request cannot be double-booked.
- **Phone Number Privacy:** Phone numbers on `templates/borrow/detail.html` remain completely hidden during `pending`, `rejected`, and `cancelled` states, and appear only when `status` is `approved`, `handed_over`, or `returned`, paired with an explanatory note.

### Files Created or Changed
- `routes/borrow.py`: Added `incoming_requests`, `approve_request`, `reject_request`, and `exclude_request_id` parameter in `_dates_overlap`.
- `templates/borrow/incoming.html`, `templates/borrow/my_requests.html`, `templates/borrow/detail.html`, `templates/base.html`: Added Incoming requests table, sub-tabs, owner decision forms with reject confirmation, conditional phone reveal, and concise `Requests` / `List item` nav links.
- `static/css/style.css`, `PROJECT_NOTES.md`: Added `.sub-tabs`, `.contact-box`, `.decision-panel` styles, and Milestone 8 notes.

### Database Tables Added
- None (uses `borrow_requests`, `users`, and `notifications` from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m8.py` passed against an isolated SQLite test database (non-owner `403` on approve/reject, phone hidden when pending/rejected, phone revealed to both parties after approval, overlap re-check blocking double-approval, and borrower notifications).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 9: Handover and return (owner mark handed over and returned buttons, timeline, `Overdue` badge).

---

## Milestone 9: Handover and Return

### Technical Decisions
- **Handover & Return Routes (`routes/borrow.py`):** Added CSRF-protected POST `/borrow/requests/<id>/handover` (`approved` -> `handed_over`) and `/return` (`handed_over` -> `returned`), enforcing owner/admin authorisation (`HTTP 403` otherwise), recording UTC timestamps (`handed_over_at`, `returned_at`), and notifying the borrower.
- **Overdue Detection (`_is_overdue`):** Compares `end_date < today_ist` (Asia/Kolkata date) when `status` is `approved` or `handed_over`, rendering an `Overdue` badge in `my_requests.html`, `incoming.html`, and `borrow/detail.html` until marked returned.
- **Timeline & Step Progression:** Displays `Requested on`, `Decision on`, `Handed over on`, and `Returned on` timestamps in IST alongside the 4-step status bar.

### Files Created or Changed
- `routes/borrow.py`: Added `_is_overdue`, `mark_handed_over`, and `mark_returned`.
- `templates/borrow/detail.html`, `templates/borrow/incoming.html`, `templates/borrow/my_requests.html`: Added handover/return buttons, timeline timestamps, and `Overdue` badges.
- `static/css/style.css`, `PROJECT_NOTES.md`: Added `.badge-group` alignment and Milestone 9 notes.

### Database Tables Added
- None (uses `borrow_requests` and `notifications` from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m9.py` passed against an isolated SQLite test database (non-owner `403` on handover/return, return-before-handover guard, `Overdue` badge before return and cleared on return, and IST timeline timestamps).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 10: Reviews and Trust Score (one review per side after return, `0`–`100` score formula, trust labels, `"How trust works"` page).

---

## Milestone 10: Reviews and Trust Score

### Technical Decisions
- **Reviews Blueprint (`routes/reviews.py`):** Added `/reviews/request/<id>` allowing only the borrower or owner (`HTTP 403` otherwise) to leave a single 1–5 star review with optional comment up to 300 characters after `status == "returned"`. Duplicate reviews are blocked cleanly via both query checks and the database unique constraint.
- **Trust Score Calculation (`compute_trust_summary`):** Implements the exact formula (`50` start, `+4` per completed exchange capped at `+24`, `(average rating - 3) * 10`, `-10` per upheld `resolved` report capped at `-30`, clamped `0` to `100`). Shows `"New member"` without a score number until a user has at least 3 reviews; thereafter shows `Building` (`< 60`), `Trusted` (`60–79`), or `Highly trusted` (`80+`).
- **Transparent Trust UI:** Updated `templates/profile/public.html` (showing trust label, completed exchanges, average rating, review count, received reviews, and link to `/trust`), `templates/items/detail.html` (live owner trust badge), and added `templates/reviews/how_trust_works.html` explaining the exact formula.

### Files Created or Changed
- `routes/reviews.py`, `templates/reviews/form.html`, `templates/reviews/how_trust_works.html`: Created reviews blueprint, review form, and How Trust Score Works page.
- `app.py`, `routes/profile.py`, `routes/items.py`, `routes/borrow.py`: Registered `reviews_bp` and wired trust summaries and exchange reviews.
- `templates/profile/public.html`, `templates/items/detail.html`, `templates/borrow/detail.html`, `templates/_icons.html`: Displayed trust badges/inputs, star ratings, and Leave a review button after return.
- `static/css/style.css`, `PROJECT_NOTES.md`: Added trust stats grid, review list styles, and Milestone 10 notes.

### Database Tables Added
- None (uses `reviews`, `borrow_requests`, and `reports` from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m10.py` passed against an isolated SQLite test database (post-return enforcement, stranger `403`, duplicate review prevention, `"New member"` hiding score under 3 reviews, `+24` exchange bonus cap, `-30` upheld report penalty cap, dismissed reports ignored, and `/trust` page).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 11: Admin dashboard, user suspend/unsuspend, item remove/restore, report queue, audit log, `make_admin.py`, temporary `seed_demo.py`, and `README.md`.

---

## Milestone 11: Admin, Helper Scripts, and README

### Technical Decisions
- **Admin Blueprint (`routes/admin.py`):** Protected every admin route with `@admin_required` (`HTTP 403` for non-admins; redirects guests to login). Added `/admin/` dashboard (simple real counts in one row + recent actions), `/admin/users` (search/filter + suspend/unsuspend preventing self-suspension), `/admin/items` (search/filter + remove/restore), `/admin/reports` (resolve/dismiss with note), and `/admin/audit-log`. Every moderation action records an `AdminAction` audit row.
- **Hidden Non-Admin Link (`templates/base.html`):** The `Admin` navbar link appears exclusively when `current_user.role == 'admin'`.
- **CLI & Seed Scripts (`make_admin.py`, `seed_demo.py`, `README.md`):** Added `make_admin.py` to promote a registered email without exposing secrets, and temporary `seed_demo.py` (refuses to run unless `APP_ENV == 'development'`, uses `@example.com` emails and documented local-only test password `SwapTest123!`, seeds realistic Mangaluru items across Kottara Chowki, Kavoor, Kadri, Bejai, Lalbagh, and Surathkal). Updated `README.md` with complete Windows Command Prompt & MySQL Workbench setup instructions.

### Files Created or Changed
- `routes/admin.py`, `templates/admin/dashboard.html`, `users.html`, `items.html`, `reports.html`, `audit_log.html`: Created admin moderation interface and audit log.
- `make_admin.py`, `seed_demo.py`, `README.md`: Created admin promotion script, temporary Mangaluru demo seeder, and final local run instructions.
- `app.py`, `templates/base.html`, `static/css/style.css`, `PROJECT_NOTES.md`: Registered `admin_bp`, conditionally added `Admin` nav link, styled admin stats/filters, and updated Milestone 11 notes.

### Database Tables Added
- None (uses `users`, `items`, `borrow_requests`, `reports`, `admin_actions`, and `notifications` from Milestone 1).

### Verification & Notes
- `test_m0.py` through `test_m11.py` passed against an isolated SQLite test database (non-admin `403` and hidden nav link, `seed_demo.py` production-mode refusal and idempotency, user suspend/unsuspend, item remove/restore, report resolve deducting 10 Trust Score points, and 5 `AdminAction` audit rows).
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306`.

### Next Step
- Milestone 12: Full Design QA pass (no new features; inspect every page at `360px`, `768px`, and `1280px` widths against `DESIGN.md`, fix any visual issues, and re-verify).

---

## Milestone 12: Design QA Pass

### Issues Found & Fixed
1. **Item card links (`templates/_macros.html`):** Fixed `item_tile()` which fell back to `/items/browse` inside macro scope because `current_app` was undefined inside Jinja macro scope; updated to link directly to `url_for('items.detail', item_id=item.id)` and added link assertions in `test_m5.py`.
2. **Admin report placeholders (`templates/admin/reports.html`):** Shortened note placeholders to `"Note (-10 trust points)"` and `"Note (no trust penalty)"` so they no longer clip on `360px` screens.
3. **Admin stacked action controls (`static/css/style.css`):** Stacked `.inline-admin-form` vertically with full-width note inputs below `1024px` (`360px` and `768px`) and top-aligned mobile table labels (`align-items: flex-start`).
4. **Admin empty-state width (`templates/admin/audit_log.html`, `users.html`, `items.html`, `reports.html`, `static/css/style.css`):** Added `.admin-section .empty-state { max-width: none; }` so empty-state boxes align cleanly to the full container width alongside the dashboard panel.
5. **Back-link touch targets (`static/css/style.css`):** Set `min-height: var(--control-height)` (`44px`) on `.breadcrumb-row a`.

### Verification & Notes
- `test_m0.py` through `test_m11.py` passed after all code and CSS fixes against an isolated SQLite test database.
- Re-verified all fixes in a live Chromium browser across `360px`, `768px`, and `1280px` against the temporary SQLite seeded server (`http://127.0.0.1:5057`): zero horizontal overflow, zero console or local asset errors, verified item tile navigation, Leaflet `1.9.4` OpenStreetMap rendering on `/profile/edit`, trust scores and privacy on `/profile/2`, and admin moderation tables.
- **Live MySQL 8 testing: NOT RUN** because MySQL 8 Server is not installed/running on `127.0.0.1:3306` in this environment.

---

## Real-World & Cloud Production Readiness

### Technical Decisions
- **Dual Database Compatibility (`config.py`, `app.py`, `requirements.txt`):** Added `psycopg[binary]` alongside `PyMySQL`, normalised `postgres://` and `postgresql://` URLs to `postgresql+psycopg://`, fell back across `DATABASE_URL_POOLED` / `POSTGRES_URL` / `POSTGRES_PRISMA_URL` when running on Vercel, and configured `NullPool` + `pool_pre_ping=True` on Vercel serverless workers while preserving `pool_recycle=280` for non-SQLite persistent servers.
- **Vercel Blob Photo Uploads (`utils.py`, `models.py`, `routes/items.py`):** Added `vercel-blob` integration inside `save_verified_image()` and `delete_uploaded_file()`. Whenever `BLOB_READ_WRITE_TOKEN` is present, Pillow-cleaned pixels (EXIF-stripped, max 1600px, max 3 MB) upload directly to Vercel Blob (`items/<uuid>.<ext>`); local runs without the token continue saving under `static/uploads/`. Expanded `ItemImage.filename` to 500 chars and added `ItemImage.url`.
- **Automatic First-Boot Schema & Health Check (`app.py`, `templates/base.html`, `templates/errors/400.html`, `templates/errors/413.html`):** Added `ProxyFix` for HTTPS behind Vercel edge proxies, `/healthz` DB check route, `/favicon.ico` SVG icon, security headers, conditional hiding of the `"Prototype - test data only"` banner when `APP_ENV == "production"`, styled `errors/400.html` (`CSRFError`) and `errors/413.html` upload limit pages, `WTF_CSRF_SSL_STRICT = False` (preventing false 400s for privacy browsers while preserving strict CSRF token validation), `before_request` automatic `db.create_all()` if tables do not exist yet, and an extra guard blocking approval of borrow requests whose borrower was suspended while pending (`routes/borrow.py`).
- **Browser Submit Protection (`static/js/main.js`):** Deferred submit-button disabling slightly with `data-submitting` locking and restored disabled buttons on `pageshow` so back navigation never leaves forms stuck.

### Files Created or Changed
- `static/favicon.svg`, `templates/errors/400.html`, `templates/errors/413.html`: Added crisp SVG icon and styled 400/413 error pages.
- `config.py`, `app.py`, `models.py`, `utils.py`, `requirements.txt`, `routes/items.py`, `routes/borrow.py`: Added Postgres support, Vercel Blob photo storage, `ProxyFix`, `/healthz`, auto-schema init, security headers, and suspended-borrower guard.
- `templates/base.html`, `templates/items/detail.html`, `templates/items/form.html`, `static/js/main.js`, `.env.example`, `init_db.py`, `make_admin.py`, `README.md`, `PROJECT_NOTES.md`: Wired `img.url`, production banner toggle, resilient JS form submission, and Vercel deployment docs.
- **Google OAuth 2.0 / OIDC Sign-In (`app.py`, `config.py`, `routes/auth.py`, `templates/auth/`):** Added `Authlib` + `requests` Google OIDC authentication (`/auth/google`, `/auth/google/callback`) requiring `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, verified Google email claims, open-redirect protection, and account suspension checks without altering the existing database schema.
- **Interactive Pendulum Wipe Hero (`templates/home.html`, `templates/base.html`, `templates/_icons.html`, `static/css/hero-pendulum.css`, `static/js/hero-pendulum.js`):** Adapted the SWAPSPACE Pendulum Wipe hero section into plain Jinja2 + CSS + vanilla JS with double-pendulum cord physics, clip-path bone/ink wipe, 6 rotating SVG charms (calculator, camera, guitar, drill, pen, flashlight), drag/brush/keyboard interactions, `prefers-reduced-motion` support, and real SWAPSPACE category and action links.
- **Black & White Storefront UI Redesign (`DESIGN.md`, `static/css/style.css`, `static/js/main.js`, `templates/base.html`, `templates/home.html`, `templates/items/detail.html`):** Unified the entire SWAPSPACE UI in pure black-and-white monochrome (`#F5F5F5` canvas, `#FFFFFF` panels, `#ECECEC` image plates, `#0A0A0A` ink, `#525252` secondary text, `#D8D8D8` hairline rules), `Inter` + `Bricolage Grotesque` typography, pill buttons, multi-column footer, Guest/account header styling, homepage category shelf strip + 3-column `How it works` cards, and item detail left-rail square gallery with grouped borrow checkout fieldsets, accessible error summary, and live duration/share preview. Removed the `"Prototype - test data only"` banner and footer notice from `templates/base.html`.
- **Optional Security Deposit (`models.py`, `app.py`, `init_db.py`, `routes/items.py`, `templates/`, `static/js/main.js`):** Added optional refundable `Item.security_deposit` (`Numeric(10, 2)`, up to `₹1,00,000`, stored as `NULL` when blank or zero) with idempotent `ensure_schema_columns()` auto-migration across PostgreSQL, MySQL 8, and SQLite; shared rupee validation/formatting in `routes/items.py`; and peer-to-peer deposit display across item create/edit forms, My items, item tiles, item detail live borrow estimator, and borrow request details.
- **6-Decimal Map Coordinate Precision (`models.py`, `utils.py`, `routes/profile.py`, `routes/items.py`, `static/js/main.js`, `templates/`):** Upgraded `latitude` (`Numeric(8, 6)`) and `longitude` (`Numeric(9, 6)`), `round_coord()`, Leaflet `roundToSix()`, form pre-fills (`.6f`), and PostgreSQL/MySQL schema upgrade logic inside `ensure_schema_columns()` so map pins stay accurate to 6 decimals while public pages continue displaying `"approx."` kilometre distances only.
- **Publish Item Error Clarity & Validation UX (`templates/_macros.html`, `templates/items/form.html`, `templates/profile/edit.html`, `templates/items/detail.html`, `routes/items.py`, `static/js/main.js`):** Added shared `error_summary()` macro and submit-button error reminder with automatic scroll/focus when `POST` validation fails (`HTTP 400`), added instant client-side photo size/type warnings, normalised typed rupee symbols/commas (`₹500`, `1,500`) in `_clean_rupee_text()`, and lowered minimum description length to 3 characters.
- **30-Day Persistent Login (`config.py`, `app.py`, `routes/auth.py`, `templates/auth/login.html`, `static/css/style.css`):** Configured `PERMANENT_SESSION_LIFETIME` and `REMEMBER_COOKIE_DURATION` to `30` days with `HttpOnly`, `SameSite=Lax`, and production `Secure` cookie flags; added a default-checked **"Keep me logged in for 30 days"** checkbox on `/auth/login`; enabled 30-day persistent sessions across login, registration, Google Sign-In, and remember-cookie session restoration while clearing both session state and `remember_token` on logout.
- **Customer Support & Admin Response Workflow (`models.py`, `routes/support.py`, `routes/admin.py`, `app.py`, `templates/support/`, `templates/admin/support.html`, `templates/base.html`, `templates/notifications/list.html`, `static/css/style.css`):** Added `SupportMessage` (`support_messages` table, auto-created via `ensure_schema_columns()`), added a **Support** button in the header, footer, and Alerts view, built `/support` for customer questions/complaints and `/support/<id>` for viewing responses, added the **Admin → Support** queue with filtering, reply form, audit log recording, and instant in-app alert delivery whose **Open** button opens the admin's response directly.
- **Android APK & PWA Setup (`android/`, `.github/workflows/build-apk.yml`, `app.py`, `config.py`, `static/downloads/swapspace.apk`, `static/manifest.webmanifest`, `static/sw.js`, `static/icons/`, `templates/home.html`, `templates/base.html`, `README.md`):** Added monochrome PWA icons, manifest, minimal CSRF-safe offline service worker, `/.well-known/assetlinks.json` Digital Asset Links endpoint matching our release signing SHA-256 fingerprint, Android Trusted Web Activity Gradle project (`app.swapspace.mangaluru`) with monochrome splash, `singleTop`/`onNewIntent` deep-link handling, and long-press shortcuts, plus direct `/download/swapspace.apk` hosting (`application/vnd.android.package-archive`) and download links on the home page, footer, and `README.md`.
- **Custom Logo Branding & Social Share Preview (`static/icons/`, `static/favicon.svg`, `templates/base.html`, `templates/home.html`, `app.py`, `static/css/`, `android/`):** Replaced brand marks across the sticky header, Pendulum Hero (dark/light), footer, browser favicons, Android launcher/round/maskable/splash icons (`v1.0.1`), and `1200x630` Open Graph (`og:image` / `twitter:image`) preview image (`static/icons/og-share.png`) so shared links display the SWAPSPACE logo instead of the latest listing photo.
- **One-Time Android Browser Download Popup (`app.py`, `templates/base.html`, `static/css/style.css`, `static/js/main.js`):** Added a crisp monochrome dialog (`"Get the SWAPSPACE app"`, **"Download app"** CTA pointing to `/download/swapspace.apk`, **"Not now"** dismiss) that appears once when opened via an external link on an Android phone browser (`localStorage` + 1-year `SameSite=Lax` cookie flag), stays hidden on desktop/iOS and repeat visits, and is suppressed inside the downloaded Android app across TWA standalone mode, `android-app://app.swapspace.mangaluru` Custom Tab launches, and WebView `X-Requested-With: app.swapspace.mangaluru` headers (`no-store` cached).
- **Mandatory +91 10-Digit Phone Gate on Listing & Requesting (`utils.py`, `app.py`, `routes/profile.py`, `routes/items.py`, `routes/borrow.py`, `templates/base.html`, `templates/items/form.html`, `templates/items/detail.html`, `static/css/style.css`, `static/js/main.js`):** Prompt signed-in users without a saved profile phone number (`#phone-required-modal`, titled **"Add number"**) with a fixed non-editable `+91` badge and numeric 10-digit input when opening `/items/new` or clicking **Send borrow request** on `/items/<id>`, showing 10-digit validation guidance only on invalid submission. Closing the popup locks `/items/new` (`#list-phone-fieldset` disabled + **Add number** notice) and cancels sending borrow requests, enforced both in JS and server-side on `POST /items/new`, `POST /borrow/request/<item_id>`, and CSRF-protected `POST /profile/phone`; users who already have a phone saved in their profile never see the popup.
- **Custom Owner Borrow Duration Limit (`models.py`, `routes/items.py`, `routes/borrow.py`, `templates/items/form.html`, `templates/items/detail.html`, `templates/items/mine.html`, `templates/_macros.html`, `templates/home.html`, `static/js/main.js`):** Removed the fixed 7-day cap and added `Item.max_borrow_days` (`INTEGER`, nullable, idempotently migrated inside `ensure_schema_columns()`). Item owners choose between **"No limit"** (`NULL`) and **"Set maximum days"** (`1–365`) when listing or editing; `BorrowRequestForm` and the live item-detail calculator enforce each item's exact limit or allow open-ended durations when set to **No limit**.
- **Indian-Law Terms & Privacy Pages (`routes/main.py`, `templates/legal/terms.html`, `templates/legal/privacy.html`, `templates/base.html`, `templates/auth/`, `static/css/style.css`):** Added public `/terms` (**Terms and Conditions** covering `IT Act, 2000` Section 79 & `IT Rules, 2021`, `Indian Contract Act, 1872` Sections 148–171 Bailment, direct peer-to-peer fees/deposits, `+91` contact privacy, prohibited items & `BNS, 2023`, and Mangaluru, Karnataka jurisdiction) and `/privacy` (**Privacy Policy** aligned with the `DPDP Act, 2023`), linked in the footer and registration/login pages.
- **Android & Web Push Notifications (`push_service.py`, `models.py`, `config.py`, `app.py`, `routes/borrow.py`, `routes/admin.py`, `vercel.json`, `static/sw.js`, `static/js/main.js`, `templates/notifications/list.html`, `templates/admin/broadcast.html`, `android/` APK `v1.0.2`):** Added Web Push (`VAPID` via `pywebpush`) + `PushSubscription` table (`push_subscriptions`) and `BorrowRequest.last_reminder_date` with automatic schema upgrades inside `ensure_schema_columns()`. Every in-app alert event (borrow requests, approvals, rejections, handovers, returns, cancellations, reviews, support tickets/replies, and admin moderation) automatically triggers encrypted push notifications after DB commit while cleaning up `404`/`410` stale endpoints. Added per-device opt-in/disable + **Send test alert** UI on `/borrow/notifications`, an admin **Broadcast** tool at `/admin/broadcast`, and a `CRON_SECRET`-authenticated daily due-today / overdue reminder job at `/internal/cron/borrow-reminders` scheduled in `vercel.json` (`0 9 * * *` `Asia/Kolkata`). Upgraded the Android Trusted Web Activity APK to `v1.0.2` (`versionCode 3`) with `POST_NOTIFICATIONS` permission, `SwapspaceDelegationService` (`DelegationService`), `NotificationPermissionRequestActivity`, and a monochrome status-bar notification icon, signed cleanly and hosted at `/download/swapspace.apk`.
- **All-India Locations & Structured Addresses (`india_districts.csv`, `india_locations.py`, `models.py`, `utils.py`, `app.py`, `routes/`, `templates/`, `static/`, `seed_demo.py`, `README.md`, `DESIGN.md`):** Removed every user-facing mention of Mangaluru and Mangaluru-specific area presets across pages, legal copy, templates, demo seeds, and docs (preserving only the internal Android `applicationId` for in-place APK upgrades without exposing it in HTML DOM). Added `india_districts.csv` (782 districts across 36 States and Union Territories) and `india_locations.py` with cached lookup, `/api/locations/districts`, and `/api/locations/estimate`. Item listing/editing, borrow requests, and profile editing now collect **State/UT**, **District** (disabled until State/UT is selected), **House/Flat no.**, **Street**, **Area/Locality**, **Landmark** (optional), and validated 6-digit **Pincode**, with an optional collapsible **Select location on map (optional)** pin picker that automatically estimates approximate coordinates when no pin is dropped. Public listings show only `area, district, state` while full pickup and borrower addresses remain hidden until a borrow request is approved; browse search and filters now support all-India **State / UT** and **District** selection.
