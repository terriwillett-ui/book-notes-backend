# Book Notes Backend

Personal reading and book notes backend. A logged-in reader can create, list, search, update, and delete their own book notes with ratings.

## Setup
Clone, create a Python 3.12 venv, activate it, pip install -r requirements.txt, cp .env.example .env, then python run.py.

## Environment variables
Set SECRET_KEY, JWT_SECRET, DATABASE_URL in .env (copied from .env.example placeholders). Never commit .env.

## Migrations
Flask-Migrate is wired; once models exist run flask db migrate then flask db upgrade. No migrations yet.

## Auth
`login_required` decorator (app/auth.py) enforces JWT on protected routes such as GET /auth/profile: verifies HS256 signature, sub and exp, sets g.current_user and g.user_id. Blueprint registered via create_app factory. Register/login at POST /auth/register and POST /auth/login (Bearer token, 3600s).
Profile: GET/PATCH /auth/profile, identity only from JWT sub (g.current_user); PATCH allowlists email/password, ignores id/role. Roles: user default, admin via role column; GET /admin/users admin-only (401 no auth, 403 non-admin).

## Book notes
BookNote owned by User via user_id FK. POST/GET /book_notes, GET/PATCH/DELETE /book_notes/<id>, all login_required; list is owner-scoped with search, rating filter, page/per_page pagination. Other owner 403, missing 404, validation 400 {code,message}.
## Docker / deploy
Dockerfile python:3.12-slim, gunicorn run:app, PORT env, flask db upgrade on start. docker-compose web 5020 with instance volume. Set SECRET_KEY, JWT_SECRET, DATABASE_URL in host env, never commit .env.

## Run with Docker Compose
Prereq: Docker (OrbStack/Docker Desktop).
`docker compose up -d --build`
Web: http://127.0.0.1:5022/health -> {"service":"book-notes","status":"ok"}
Postgres db service, data in pgdata volume (survives `docker compose down`; `down -v` wipes it).
Env: SECRET_KEY, JWT_SECRET, DATABASE_URL (see .env.example; compose dev defaults, set real secrets in production).
Stop: `docker compose down`

## Live deployment
https://book-notes-backend-zglk.onrender.com/health (Render free, Docker, branch unit4-deploy, tag v1.0; may sleep, first request slow)
