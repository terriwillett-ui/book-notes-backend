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
