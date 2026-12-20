# Book Notes Backend

Personal reading and book notes backend. A logged-in reader can create, list, search, update, and delete their own book notes with ratings.

## Setup
Clone, create a Python 3.12 venv, activate it, pip install -r requirements.txt, cp .env.example .env, then python run.py.

## Environment variables
Set SECRET_KEY, JWT_SECRET, DATABASE_URL in .env (copied from .env.example placeholders). Never commit .env.

## Migrations
Flask-Migrate is wired; once models exist run flask db migrate then flask db upgrade. No migrations yet.
