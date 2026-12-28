# Alembic Database Migrations Guide

## What is Alembic?
**Alembic** is the standard database migration tool for SQLAlchemy. It tracks every change to your database tables (adding columns, renaming fields, adding indexes/constraints) as versioned Python files inside `migrations/versions/`.

## Why use Alembic instead of `create_all()`?
- SQLAlchemy's `Base.metadata.create_all()` **only creates missing tables** — it **never modifies existing tables** when you add or change columns in `app/models.py`.
- Dropping and recreating tables loses all your real data!
- **Alembic solves this** by recording step-by-step `upgrade()` and `downgrade()` scripts so you can safely evolve your PostgreSQL database while keeping every existing row intact.

## How it is configured in this project
- **`alembic.ini`** — Alembic settings (`script_location = migrations`).
- **`migrations/env.py`** — Automatically loads `DATABASE_URL` from `.env` (via `app.database`) and `Base.metadata` (via `app.models`).
- **`migrations/versions/0001_initial_schema.py`** — Baseline migration matching all 7 tables (`users`, `categories`, `courses`, `students`, `enrollments`, `materials`, `material_progress`).

## Common Commands

Run from `E:\Course & student management system`:

```powershell
# Check which migration version the database is currently on
.\venv\Scripts\python.exe -m alembic current

# View migration history
.\venv\Scripts\python.exe -m alembic history

# Create a new migration after editing app/models.py
.\venv\Scripts\python.exe -m alembic revision --autogenerate -m "add new field"

# Apply all pending migrations to PostgreSQL
.\venv\Scripts\python.exe -m alembic upgrade head

# Roll back the most recent migration
.\venv\Scripts\python.exe -m alembic downgrade -1
```

> **Note for existing databases:** On this machine, `course_db` has already been stamped at `0001_initial_schema (head)`. On a brand-new empty PostgreSQL database, simply run `alembic upgrade head`.
