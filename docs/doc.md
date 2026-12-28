# Course & Student Management System — Architecture & Documentation

Detailed project structure, architecture, and reference links. For quick setup and running instructions, see [README.md](../README.md).

---

## Documentation Guides
- **[API_EXAMPLES.md](API_EXAMPLES.md)** — Sample JSON requests & responses for every endpoint and error case
- **[SYSTEM_DESIGN.md](SYSTEM_DESIGN.md)** — Architecture breakdown (`app/` vs `app/routers/`), validation, transaction rollback, uploads, and design decisions
- **[ALEMBIC_GUIDE.md](ALEMBIC_GUIDE.md)** — What Alembic is, why it is used, and migration commands
- **[SWAGGER_TESTING.md](SWAGGER_TESTING.md)** — Step-by-step Swagger UI testing guide

---

## Project Structure (Single Source of Truth)

Every piece of logic lives in **one place** — there are no duplicate files:

```text
Course & student management system/
├── .streamlit/config.toml     # Streamlit theme & 500 MB upload limit
├── app/
│   ├── routers/               # HTTP endpoints ONLY
│   │   ├── dashboard.py       # / (health) and /dashboard/stats
│   │   ├── categories.py      # /categories CRUD
│   │   ├── courses.py         # /courses CRUD + activate/deactivate + delete
│   │   ├── students.py        # /students CRUD + activate/deactivate + delete
│   │   ├── enrollments.py     # /enrollments & rosters
│   │   ├── materials.py       # /materials CRUD, chunked upload & download
│   │   └── progress.py        # Student material & course progress tracking
│   ├── main.py                # App setup ONLY (error handlers & routers)
│   ├── database.py            # PostgreSQL engine, Base, get_db with rollback
│   ├── models.py              # SQLAlchemy ORM tables, constraints & utc_now()
│   ├── schemas.py             # Pydantic v2 validation & response schemas
│   ├── crud.py                # Database operations, pagination & batched queries
│   ├── deps.py                # Shared 404 lookup dependencies
│   └── errors.py              # Global user-friendly error handlers
├── web/
│   ├── views/                 # Streamlit pages (categories, courses, students, enrollments, materials, progress)
│   ├── api.py                 # Reusable HTTP client helper
│   ├── config.py              # API_BASE_URL (default: http://127.0.0.1:8002)
│   └── styles.py              # Light + dark combined theme CSS & components
├── migrations/                # Alembic migrations
│   ├── env.py                 # Reads DATABASE_URL & Base.metadata from app/
│   ├── script.py.mako
│   └── versions/
│       ├── 0001_initial_schema.py
│       └── 0002_remove_rbac_tables.py
├── docs/                      # Detailed API, design, Alembic, Swagger & architecture docs
├── tests/test_api.py          # Isolated SQLite pytest suite (never alters PostgreSQL data)
├── alembic.ini
├── .env.example               # Ready-to-copy environment template
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
├── run.ps1                    # One-command Windows launcher
└── streamlit_app.py           # Streamlit entry point
```

---

## Sample Request & Response

**Create Course (`POST /courses`):**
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

See [API_EXAMPLES.md](API_EXAMPLES.md) for all modules.
