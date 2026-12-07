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

---

## Build Status
- **Current milestone:** Milestone 1 — Database
- **Completed:** Milestone 0 (Skeleton & design system) and Milestone 1 (Models, `init_db.py`, and MySQL Workbench SQL; verified in SQLite test DB and MySQL 8 DDL compiler)
- **Next milestone:** Milestone 2 — Accounts (`routes/auth.py`, register, login, logout, and suspension check)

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
