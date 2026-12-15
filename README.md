# NOKUBI TODO — Full-Stack To-Do List Web Application

A clean, responsive, multi-user To-Do List web application built with **FastAPI**, **Jinja2**, **SQLAlchemy**, **Argon2 (`pwdlib[argon2]`)**, and **Google OAuth (`authlib`)**.

---

## Live Demo & Judge Credentials

- **Live URL:** https://nokubi-todo.onrender.com
- **Judge Test Account:**
  - **Email:** testtodo@gmail.com 
  - **Password:** 123456 

---

## Features

- **Authentication & Security**
  - Email & password sign-up/login using Argon2 password hashing (`pwdlib[argon2]`).
  - Google OpenID Connect Sign-In (`authlib` + `httpx`).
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
     

4. **Run the development server**

   ```bash
   uvicorn app.main:app --reload
   ```

   Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

---


