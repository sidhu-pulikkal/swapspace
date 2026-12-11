# SWAPSPACE — Hyperlocal Peer-to-Peer Borrowing (Mangaluru)

SWAPSPACE is a hyperlocal peer-to-peer borrowing web application for students and neighbours in Mangaluru, supporting both local testing (MySQL 8 + local uploads) and cloud production deployment on Vercel (PostgreSQL + Vercel Blob).

## Tech Stack
- **Backend:** Python 3.11+, Flask (Blueprints, app factory), Flask-SQLAlchemy, PyMySQL (MySQL 8), `psycopg` (PostgreSQL), Flask-Login, Flask-WTF (CSRF), Werkzeug password hashing, Pillow, python-dotenv, email-validator, `vercel-blob`
- **Databases:** MySQL 8 or PostgreSQL (such as Neon / Prisma Postgres)
- **Frontend:** Jinja2 templates, plain CSS, plain JavaScript, Leaflet `1.9.4` with OpenStreetMap tiles (loaded only on map-picker pages)

---

## Setup & Run Instructions (Windows 11 Command Prompt)

### 1. Create the virtual environment and install dependencies
```bat
cd /d D:\studies\swapspace
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Create the MySQL 8 database and user (MySQL Workbench)
Open MySQL Workbench, connect as `root`, replace `'choose_a_strong_password_here'` with a strong password, and run:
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

### 3. Configure `.env`
Copy `.env.example` to `.env` if you do not have `.env` yet:
```bat
copy .env.example .env
```
Edit `.env` and set:
- `APP_ENV=development`
- `FLASK_DEBUG=1`
- `SECRET_KEY=` a random string at least 32 characters long
- `DATABASE_URL=mysql+pymysql://swapspace_user:your_password_here@127.0.0.1:3306/swapspace_db`

### 4. Create database tables
```bat
python init_db.py
```

### 5. Optional: Seed temporary Mangaluru demo data or promote an admin
**Temporary demo seeder** (refuses to run unless `APP_ENV=development`; uses `@example.com` emails and local-only password `SwapTest123!`):
```bat
python seed_demo.py
```
Demo accounts created: `admin@example.com`, `ananya@example.com`, `rohan@example.com`, `meera@example.com`, `karthik@example.com`.

To promote any registered account to admin:
```bat
python make_admin.py student@example.com
```

### 6. Start the local server
```bat
python app.py
```
Open `http://127.0.0.1:5000` in your browser. Press `Ctrl+C` in Command Prompt to stop.

---

## Deploying to Vercel (Production)
1. Provision a PostgreSQL database (for example **Neon** or **Prisma Postgres** via Vercel Dashboard -> **Storage / Marketplace**) connected to your Vercel project, or set `DATABASE_URL` to a reachable MySQL 8 / PostgreSQL URL.
2. Connect a **Vercel Blob** store (`BLOB_READ_WRITE_TOKEN`) so uploaded item photos persist in cloud storage instead of ephemeral server disk.
3. Ensure Vercel Environment Variables include `APP_ENV=production`, a 32+ character `SECRET_KEY`, `DATABASE_URL` (or `POSTGRES_URL`), and `BLOB_READ_WRITE_TOKEN`, then redeploy. Tables are created automatically on first request if absent, and `/healthz` reports database status.
4. *(Optional)* To enable **Continue with Google** using real Google accounts: create an OAuth 2.0 Web Client in Google Cloud Console (`APIs & Services` -> `Credentials`), add `https://your-domain/auth/google/callback` (and `http://127.0.0.1:5000/auth/google/callback` for local testing) as Authorized redirect URIs, and add `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` to Vercel Environment Variables (or `.env`) before redeploying.

---

## Project Notes & Rules
- Project guidelines: [AGENTS.md](AGENTS.md)
- Design specification: [DESIGN.md](DESIGN.md)
- Milestone build log & beginner glossary: [PROJECT_NOTES.md](PROJECT_NOTES.md)
