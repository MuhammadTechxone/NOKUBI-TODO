# NOKUBI TODO — Full-Stack To-Do List Web Application

A clean, responsive, multi-user To-Do List web application built with **FastAPI**, **Jinja2**, **SQLAlchemy**, **Argon2 (`pwdlib[argon2]`)**, and **Google OAuth (`authlib`)**.

---

## Live Demo & Judge Credentials

- **Live URL:** `https://your-app-url.onrender.com` *(replace with deployed URL)*
- **Judge Test Account:**
  - **Email:** `judge@example.com` *(replace with seeded/test account)*
  - **Password:** `changeme123` *(replace with test password)*

---

## Features

- **Authentication & Security**
  - Email & password sign-up/login using Argon2 password hashing (`pwdlib[argon2]`).
  - Google OpenID Connect Sign-In (`authlib` + `httpx`), with graceful handling when OAuth credentials are not configured.
  - Signed HTTP-only session cookies via Starlette `SessionMiddleware` (`same_site="lax"`, 7-day `max_age`, `https_only=True` in production).
  - Protected dashboard and `/lists/*` routes that immediately redirect unauthenticated visitors to `/login`.
- **Lists & Tasks**
  - Create, rename, and delete lists (with browser confirmation before deletion).
  - Sidebar displays all user lists with live counts of open (`is_done=False`) tasks.
  - Add, inline-edit, toggle (done/open), and delete tasks.
  - Completed tasks are visually distinguished (strikethrough + muted styling) and sorted below open tasks.
  - Strict ownership enforcement on every database query (`TodoList.user_id == current_user.id`).
- **Responsive UI**
  - Zero-build-step CSS designed for both mobile viewports (375px+) and desktop browsers.

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Starlette Sessions
- **Templating & UI:** Jinja2 HTML Templates, Vanilla CSS, Minimal Vanilla JS
- **Database & ORM:** SQLAlchemy 2.0 (SQLite locally, PostgreSQL in production)
- **Auth:** `pwdlib[argon2]`, `authlib`, `httpx`

---

## Local Setup

1. **Create and activate a virtual environment**

   ```bash
   python -m venv venv
   ```

   - **macOS / Linux:** `source venv/bin/activate`
   - **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**

   Copy `.env.example` to `.env` and update values as needed:

   ```bash
   cp .env.example .env
   ```

   Key variables:
   - `ENVIRONMENT=development`
   - `SECRET_KEY=<generate-a-long-random-string>`
   - `DATABASE_URL=sqlite:///./todo.db`
   - `GOOGLE_CLIENT_ID=` *(optional locally)*
   - `GOOGLE_CLIENT_SECRET=` *(optional locally)*

4. **Run the development server**

   ```bash
   uvicorn app.main:app --reload
   ```

   Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

---

## Deployment Guide (Render / Railway)

1. **Create a PostgreSQL database** on Render or Railway and copy its connection string to `DATABASE_URL` (`app/config.py` automatically normalizes `postgres://` to `postgresql://`).
2. **Set production environment variables:**
   - `ENVIRONMENT=production`
   - `SECRET_KEY=<strong-random-32+-char-secret>`
   - `DATABASE_URL=<your-postgres-url>`
   - `GOOGLE_CLIENT_ID=<your-google-client-id>` *(optional)*
   - `GOOGLE_CLIENT_SECRET=<your-google-client-secret>` *(optional)*
3. **Start command:**

   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"
   ```

4. **Google OAuth Redirect URI (if using Google Sign-In):**
   Add `https://<your-domain>/auth/google` to **Authorized redirect URIs** in your Google Cloud Console OAuth 2.0 Client settings.
