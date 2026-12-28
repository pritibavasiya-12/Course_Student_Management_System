# Course & Student Management System

A modular **FastAPI + PostgreSQL** backend (`APIRouter` architecture) with **JWT Authentication**, **Role-Based Access Control (RBAC)**, **Alembic database migrations**, clean global error handling, and a **Streamlit** frontend.

All records are entered dynamically through the UI or REST API — no static or pre-seeded data is hardcoded.

---

## Documentation Guides (`docs/`)
- **[docs/API_EXAMPLES.md](docs/API_EXAMPLES.md)** — Full sample JSON requests & responses for every endpoint and error case
- **[docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md)** — Architecture breakdown (`app/` vs `app/routers/`), JWT/RBAC flow, uploads, and design decisions
- **[docs/ALEMBIC_GUIDE.md](docs/ALEMBIC_GUIDE.md)** — What Alembic is, why it is used, and migration commands
- **[docs/SWAGGER_TESTING.md](docs/SWAGGER_TESTING.md)** — Step-by-step Swagger UI testing with JWT Authorize

---

## Role-Based Access Control (RBAC)

| Role | Permissions |
|---|---|
| **Admin** (`admin`) | Full access to all modules including creating, updating, and **deleting** courses, students, and categories. |
| **Instructor** (`instructor`) | Create and manage **your own courses**, manage students, enroll students/manage materials in your courses, and track progress. Cannot delete courses (`403`). |
| **Student** (`student`) | Browse active courses, self-enroll, view/download materials for **enrolled courses only**, and update own progress. Cannot create/update/delete courses or materials (`403`). |

---

## Project Structure (Single Source of Truth)

Every piece of logic lives in **one place** — there are no duplicate files:

```text
Course & student management system/
├── .streamlit/config.toml     # Streamlit theme & 500 MB upload limit
├── app/
│   ├── routers/               # HTTP endpoints ONLY
│   │   ├── auth.py            # /auth/register, /login, /token, /me, /users
│   │   ├── dashboard.py       # / (health) and /dashboard/stats
│   │   ├── categories.py      # /categories CRUD
│   │   ├── courses.py         # /courses CRUD + activate/deactivate + delete
│   │   ├── students.py        # /students CRUD + activate/deactivate + delete
│   │   ├── enrollments.py     # /enrollments & rosters
│   │   ├── materials.py       # /materials CRUD, chunked upload & download
│   │   └── progress.py        # Student material & course progress tracking
│   ├── main.py                # App setup ONLY (lifespan, error handlers, routers)
│   ├── database.py            # PostgreSQL engine, Base, get_db session
│   ├── models.py              # SQLAlchemy ORM tables & constraints
│   ├── schemas.py             # Pydantic v2 validation & response schemas
│   ├── crud.py                # Database operations & queries
│   ├── security.py            # bcrypt hashing, JWT tokens, RBAC dependencies
│   ├── deps.py                # Shared 404 lookup dependencies
│   └── errors.py              # Global user-friendly error handlers
├── web/
│   ├── views/                 # Streamlit pages (auth, categories, courses, students, enrollments, materials, progress)
│   ├── api.py                 # HTTP client attaching JWT Bearer token automatically
│   ├── config.py              # API_BASE_URL (default: http://127.0.0.1:8002)
│   └── styles.py              # Light + dark combined theme CSS & components
├── migrations/                # Alembic migrations
│   ├── env.py                 # Reads DATABASE_URL & Base.metadata from app/
│   ├── script.py.mako
│   └── versions/0001_initial_schema.py
├── docs/                      # Detailed API, design, Alembic & Swagger guides
├── tests/test_api.py          # Isolated pytest suite (never alters PostgreSQL data)
├── alembic.ini
├── .env.example               # Ready-to-copy environment template
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── run.ps1                    # One-command Windows launcher
└── streamlit_app.py           # Streamlit entry point
```

---

## Quick Start (Windows)

```powershell
cd "E:\Course & student management system"

# 1. Create virtual environment & install dependencies
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 2. Copy environment config (ready to run with default local postgres:postgres)
copy .env.example .env

# 3. Apply database migrations (after creating database: CREATE DATABASE course_db;)
.\venv\Scripts\python.exe -m alembic upgrade head

# 4. Run both FastAPI (8002) and Streamlit (8501)
.\run.ps1
```

Or run in separate terminals:
```powershell
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8002
.\venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

- **Streamlit UI:** http://127.0.0.1:8501
- **Swagger UI:** http://127.0.0.1:8002/docs

---

## Sample Request & Response

**Create Course (`POST /courses` with `Authorization: Bearer <token>`):**
```json
{
  "title": "Python Basics",
  "description": "Introduction to Python programming",
  "duration_weeks": 8,
  "category_id": 1
}
```
**Response (`201 Created`):**
```json
{
  "id": 1,
  "title": "Python Basics",
  "description": "Introduction to Python programming",
  "duration_weeks": 8,
  "category_id": 1,
  "instructor_id": 2,
  "is_active": true,
  "category": { "id": 1, "name": "Python", "description": "Python courses" }
}
```
**Error Example — Very Large Input (`duration_weeks: 999999` → `422`):**
```json
{
  "detail": "Invalid input: duration_weeks: Input should be less than or equal to 520",
  "errors": ["duration_weeks: Input should be less than or equal to 520"]
}
```

See [docs/API_EXAMPLES.md](docs/API_EXAMPLES.md) for all modules.

---

## System Design & Development Considerations
- **Clean Separation of Concerns:** `main.py` wires the app only; `routers/` handles HTTP only; `crud.py` handles DB queries; `schemas.py` handles validation; `security.py` handles JWT/RBAC; `errors.py` guarantees readable error responses.
- **Friendly Error Handling:** Global handlers catch validation errors (`422`), unique/FK constraint violations (`409`/`400`), overflow/data errors (`400`), and unexpected errors (`500`) without exposing stack traces.
- **Database Evolution with Alembic:** Use `alembic revision --autogenerate -m "..."` and `alembic upgrade head` rather than dropping tables (see [docs/ALEMBIC_GUIDE.md](docs/ALEMBIC_GUIDE.md)).
- **Streaming File/Video Uploads:** Written in 1 MB chunks to `uploads/materials/` (≤ 50 MB) and `uploads/videos/` (≤ 500 MB) to prevent memory spikes.

---

## Testing

```powershell
.\venv\Scripts\python.exe -m pytest -v
```
Runs against an isolated in-memory SQLite database so your live PostgreSQL `course_db` data is never modified or truncated.
