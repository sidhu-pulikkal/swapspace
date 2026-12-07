# AGENTS.md — SWAPSPACE Project Ground Rules

This file holds the rules for building **SWAPSPACE**, a hyperlocal peer-to-peer borrowing web app for students and neighbours in Mangaluru. It is a working local MVP (Minimum Viable Product) for student testing only, never for public deployment.

## Language & Teaching Style
- Use **Indian English** spelling throughout copy, comments, and documentation (`colour`, `neighbour`, `organisation`).
- Keep code simple, readable, and well structured, with plain-English comments a 2nd-year CSE beginner can follow.
- When introducing a technical term in documentation or explanations, explain it in one plain sentence the first time it appears.

## Project Folder & Scope
- Work strictly inside `D:\studies\swapspace`.
- Ignore unrelated old files if any exist (`index.html`, `script.js`, `styles.css`, `admin.html`) and never delete them without asking first.

## Ground Rules (Mandatory)
1. **Build ONE milestone at a time**, in the defined order (Milestone 0 to 12). After each milestone, summarise what changed and wait for confirmation before starting the next.
2. **Never build features outside the current milestone.**
3. **Never claim code works unless actually run.** If code could not be run, state `"NOT RUN"` and give exact test steps. Never claim a page looks right unless actually viewed; otherwise state `"NOT VIEWED"`.
4. **Secrets come only from `.env`** (`SECRET_KEY`, `DATABASE_URL`). Never print, log, or display passwords, password hashes, `.env` contents, or `SECRET_KEY`.
5. **Every data change is a POST form with a CSRF token.**
6. **Ownership and admin authorisation:** Any action that edits, approves, cancels, deletes, or reviews a record must check that the current user owns it or is an admin, and return HTTP 403 otherwise.
7. **SQLAlchemy queries only.** Never build SQL strings from user input.
8. **Escape all output.** Never mark user-submitted text as safe in templates.
9. **Keep code simple**, with plain-English comments a beginner can follow.
10. **Update `PROJECT_NOTES.md` after every milestone.**
11. **Design rules in `DESIGN.md` are mandatory** and apply to every page built.
12. **Do not rewrite working logic just to change appearance.** Preserve security rules and workflows. If a design change genuinely needs a logic or database change, explain why first and ask before changing it.

## Fixed Tech Stack (Do Not Substitute)
- **Backend:** Python 3.11+, Flask (Blueprints, app factory)
- **Database:** MySQL 8 with Flask-SQLAlchemy and PyMySQL
- **Auth & Security:** Flask-Login, Flask-WTF (CSRF), Werkzeug password hashing
- **Utilities:** Pillow, python-dotenv, email-validator
- **Frontend:** Jinja2 templates, plain CSS, plain JavaScript (no frameworks, no build tools, no CSS libraries)
- **Maps (profile & item forms only):** Leaflet with OpenStreetMap tiles (show attribution, pinned version, load only on pages that show a map)

## Out of Scope
- Real payments or platform-held deposits
- QR codes
- Firebase or push notifications
- Borrow Circles, Emergency Borrow, chat, mobile apps, or AI features in the product
- Public deployment (must listen on `127.0.0.1` only)

## Exact Project Structure
- Root: `AGENTS.md`, `DESIGN.md`, `PROJECT_NOTES.md`, `README.md`, `app.py`, `config.py`, `extensions.py`, `models.py`, `utils.py`, `init_db.py`, `make_admin.py`, `seed_demo.py`, `requirements.txt`, `.env.example`, `.gitignore`
- `routes/`: `__init__.py`, `main.py`, `auth.py`, `profile.py`, `items.py`, `borrow.py`, `reviews.py`, `admin.py`
- `templates/`: `base.html`, `home.html`, `_icons.html`, `_macros.html`, and folders `auth/`, `profile/`, `items/`, `borrow/`, `reviews/`, `notifications/`, `admin/`, `errors/`
- `static/`: `css/style.css`, `js/main.js`, `uploads/README.txt`

## Security & Runtime Requirements
- Session cookies: `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = 'Lax'`.
- Debug mode enabled only when `FLASK_DEBUG=1` and `APP_ENV` is not `production`.
- Listen on `127.0.0.1` only.
- Raise a clear startup error if `SECRET_KEY` is missing or shorter than 32 characters, or if `DATABASE_URL` is missing.
- Every page displays the `"Prototype - test data only"` banner.
