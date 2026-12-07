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

---

## Build Status
- **Current milestone:** Milestone 0 — Skeleton and design system
- **Completed:** Milestone 0 files created and verified locally
- **Next milestone:** Milestone 1 — Database (`models.py`, `init_db.py`, and MySQL Workbench SQL setup)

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
