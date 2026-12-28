# Course & Student Management System

A web app to manage course categories, courses, students, enrollments, learning materials (web URLs, documents, images, and videos), and student progress.

| Part | What it is | Address |
|---|---|---|
| Streamlit UI | Manage categories, courses, students, enrollments, materials, and progress | http://127.0.0.1:8501 |
| API | All the rules and data (FastAPI and PostgreSQL) | http://127.0.0.1:8002/docs |

This page shows how to run it on your computer. For everything else (structure, features, all endpoints, design decisions, and sample requests), read [docs/doc.md](docs/doc.md).

## What you need

| Program | Check that you have it |
|---|---|
| Python 3.10 or newer (tested on 3.12) | `python --version` |
| PostgreSQL 14 or newer, running | `pg_isready` |
| Git | `git --version` |

The commands below are for Windows (PowerShell).

## Setup

You do this only once. Run all commands in the same terminal, one after the other.

**1. Get the code**

```powershell
git clone https://github.com/pritibavasiya-12/course_student_management.git
cd "E:\Course & student management system"
```

**2. Install the Python packages**

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

**3. Create the database**

In pgAdmin (Query Tool) or `psql`:

```sql
CREATE DATABASE course_db;
```

**4. Create your settings file**

```powershell
copy .env.example .env
```

Does your PostgreSQL use a different user name or password? Change this line in `.env`:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/course_db
```

**5. Create the tables**

```powershell
.\venv\Scripts\python.exe -m alembic upgrade head
```

## Run

```powershell
.\run.ps1
```

This starts both the FastAPI backend (`8002`) and the Streamlit UI (`8501`). Press `Ctrl+C` to stop.

Or start them in two separate terminals:

```powershell
# Terminal 1 — FastAPI Backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8002

# Terminal 2 — Streamlit UI
.\venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

## First steps

The database starts empty, so there is nothing to enroll yet.

1. Open http://127.0.0.1:8501.
2. **Categories:** add a category (for example: Python, Web Development, Data Science, AI/ML).
3. **Courses:** add a course under that category.
4. **Students:** register a student (Year / Month / Day picker supports `1950`–`2026`).
5. **Enrollments:** enroll the student in an active course.
6. **Materials:** add a web link (`http://` or `https://`) or upload a file/video (`PDF`, `DOCX`, `PPTX`, `XLSX`, images, `MP4`, `MOV`, `AVI`).
7. **Progress:** mark materials `started` or `completed` — course status updates automatically.

## Get the newest version

```powershell
git pull origin main
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\venv\Scripts\python.exe -m alembic upgrade head
```

## Run the tests

The tests use an isolated in-memory SQLite database, so your PostgreSQL `course_db` data is never modified or erased.

```powershell
.\venv\Scripts\python.exe -m pytest -v
```

## If something does not work

| Problem | Solution |
|---|---|
| `Port 8002 is already in use` | It is still running in another terminal. Press `Ctrl+C` there. |
| `connection refused` on port 5432 | PostgreSQL is not running. Start the PostgreSQL service and try again. |
| `database "course_db" does not exist` | Do step 3 again. |
| `role "..." does not exist` or `password authentication failed` | Put your PostgreSQL user and password into `.env`, see step 4 (URL-encode `@`, `:`, `/`, `#`). |
| Tables are missing | `main.py` does not auto-create tables. Run step 5 (`alembic upgrade head`). |
| `pip.exe` / `uvicorn.exe` blocked by Application Control | Use `.\venv\Scripts\python.exe -m ...` instead of the `.exe` wrappers. |
| Upload returns `400` | Only `http://`/`https://` web links and allowed file types (`PDF`, `DOCX`, `DOC`, `PPTX`, `PPT`, `XLSX`, `XLS`, images, `MP4`, `MOV`, `AVI`) are accepted. |
