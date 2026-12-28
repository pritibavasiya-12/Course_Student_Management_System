# Course & Student management System

A modular **FastAPI + PostgreSQL** backend with **Alembic migrations** and a **Streamlit** frontend to manage categories, courses, students, enrollments, learning materials (web URLs & file/video uploads), and student progress tracking.

> For full project architecture, folder structure, sample requests/responses, and system design, see **[docs/doc.md](docs/doc.md)**.

## What you need

- **Python 3.10+** (tested on Python 3.12)
- **PostgreSQL 14+** running locally (default port `5432`)
- **Git** (for pulling updates)

## Setup

1. Open PowerShell in the project folder:
   ```powershell
   cd "E:\Course & student management system"
   ```

2. Create a virtual environment and install dependencies:
   ```powershell
   python -m venv venv
   .\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   ```

3. Create the PostgreSQL database (in `psql` or pgAdmin Query Tool):
   ```sql
   CREATE DATABASE course_db;
   ```

4. Copy `.env.example` to `.env` (edit credentials if yours differ from `postgres` / `postgres`):
   ```powershell
   copy .env.example .env
   ```

5. Run Alembic migrations to create the tables:
   ```powershell
   .\venv\Scripts\python.exe -m alembic upgrade head
   ```

6. Start both servers (FastAPI on port `8002` + Streamlit on port `8501`):
   ```powershell
   .\run.ps1
   ```
   Or start them in two separate terminals:
   ```powershell
   # Terminal 1 — FastAPI Backend
   .\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8002

   # Terminal 2 — Streamlit UI
   .\venv\Scripts\python.exe -m streamlit run streamlit_app.py
   ```

## First steps

1. Open **Streamlit UI:** http://127.0.0.1:8501 (or **Swagger UI:** http://127.0.0.1:8002/docs).
2. Add data dynamically in this order:
   1. **Categories** — create a category (e.g., Python, Data Science, AI/ML).
   2. **Courses** — create a course under that category.
   3. **Students** — register a student (DOB picker supports **1950–2026**).
   4. **Enrollments** — enroll the student in an active course.
   5. **Materials** — add a web link (`http://` / `https://`) or upload a PDF, Office doc, image, or video (`MP4`, `MOV`, `AVI`).
   6. **Progress** — mark materials `started` or `completed` (course status updates automatically).

## Get the newest version

```powershell
cd "E:\Course & student management system"
git pull origin main
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m alembic upgrade head
```

## Run the tests

```powershell
cd "E:\Course & student management system"
.\venv\Scripts\python.exe -m pytest -v
```
Tests run against an isolated in-memory SQLite database — your PostgreSQL `course_db` data is never modified or erased.

## If something does not work

- **`password authentication failed for user "postgres"`** — Check the password in `.env` and URL-encode special characters (`@` → `%40`, `:` → `%3A`, `/` → `%2F`, `#` → `%23`).
- **`database "course_db" does not exist`** — Run `CREATE DATABASE course_db;` in PostgreSQL, then run `python -m alembic upgrade head`.
- **Tables are missing** — `main.py` does not auto-create tables; run `.\venv\Scripts\python.exe -m alembic upgrade head`.
- **Port `8002` or `8501` is already in use** — Stop the old terminal (`Ctrl + C`), or start Uvicorn on another port (e.g., `--port 8003`) and set `$env:API_BASE_URL="http://127.0.0.1:8003"` before launching Streamlit.
- **`.exe` blocked by Windows Application Control** — Run commands with `.\venv\Scripts\python.exe -m ...` instead of `pip.exe`, `uvicorn.exe`, or `streamlit.exe`.
- **File upload rejected (`400`)** — Only `http://`/`https://` web links and allow-listed uploads (`PDF`, `DOCX`, `DOC`, `PPTX`, `PPT`, `XLSX`, `XLS`, `PNG`, `JPG`, `JPEG`, `WEBP`, `GIF`, `MP4`, `MOV`, `AVI`) are accepted.
