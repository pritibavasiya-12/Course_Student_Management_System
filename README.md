# Course & Student Management System

A full-stack **Course & Student Management System** built with a modular **FastAPI + PostgreSQL** backend (`APIRouter` architecture) and a modern **Streamlit** frontend with a combined light/dark theme.

All records are entered dynamically through the Streamlit UI or REST API — no static or pre-seeded data is hardcoded.

---

## Features

| Module | Capabilities |
|---|---|
| **Category Management** | Create, list, view, update, and delete course categories (prevents duplicate names and deleting categories linked to courses). |
| **Course Management** | Create, list, filter (`is_active`, `category_id`), update, activate, and deactivate courses linked to categories. |
| **Student Management** | Register students with duplicate-email prevention, view profiles, update contact details, and activate/deactivate accounts. |
| **Course Enrollment** | Enroll active students in active courses, prevent duplicate enrollments at both API and DB levels, view student courses or course rosters, and update statuses (`active`, `completed`, `dropped`). |
| **Course Material Management** | Add materials via **external URL / video link**, **validated local file path**, or **direct streaming upload** (max 50 MB documents/images, max 500 MB videos). Supports `PDF`, `DOCX`, `DOC`, `PPTX`, `PPT`, `XLSX`, `XLS`, `PNG`, `JPG`, `JPEG`, `WEBP`, `GIF`, `MP4`, `MOV`, and `AVI`. Includes inline video/image preview, download, update, and delete (with managed file cleanup). |
| **Student Progress Tracking** | Track `started` and `completed` learning materials per student, compute per-course completion percentages, and automatically mark enrollments as `completed` when all materials in a course are finished. |
| **Dashboard Analytics API** | Real-time aggregate statistics endpoint (`GET /dashboard/stats`) exposing counts and breakdowns for categories, courses, students, enrollments, and materials. |

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, Uvicorn
- **Database:** PostgreSQL 16, SQLAlchemy 2.x, Psycopg 3
- **Frontend:** Streamlit (custom CSS light + dark combined theme, button-based sidebar navigation)
- **File Handling:** Chunked streaming uploads (1 MB buffer) via FastAPI `UploadFile` and `FileResponse` (HTTP Range support for video playback)
- **Testing:** Pytest, FastAPI `TestClient` (`httpx`)

---

## Project Structure

```text
Course & student management system/
├── .streamlit/
│   └── config.toml            # Streamlit theme and server config (port 8501, maxUploadSize 500 MB)
├── app/
│   ├── routers/               # Modular FastAPI APIRouter packages
│   │   ├── __init__.py
│   │   ├── categories.py      # /categories endpoints
│   │   ├── courses.py         # /courses endpoints
│   │   ├── students.py        # /students endpoints
│   │   ├── enrollments.py     # /enrollments & roster endpoints
│   │   ├── materials.py       # /materials CRUD, chunked upload & download
│   │   └── progress.py        # Student material & course progress endpoints
│   ├── __init__.py
│   ├── database.py            # SQLAlchemy engine, SessionLocal, Base, get_db
│   ├── deps.py                # Shared FastAPI lookup/404 dependencies
│   ├── models.py              # PostgreSQL ORM models & constraints
│   ├── schemas.py             # Pydantic v2 request/response schemas
│   ├── crud.py                # Database operations & progress aggregation logic
│   └── main.py                # FastAPI app initialization, lifespan, health & stats routes
├── web/
│   ├── views/                 # Streamlit pages (one module per feature)
│   │   ├── __init__.py
│   │   ├── categories.py
│   │   ├── courses.py
│   │   ├── students.py
│   │   ├── enrollments.py
│   │   ├── materials.py       # Unified URL / path / file & video upload UI
│   │   └── progress.py
│   ├── __init__.py
│   ├── api.py                 # Reusable HTTP client wrapping backend endpoints
│   ├── config.py              # API_BASE_URL configuration (default: http://127.0.0.1:8002)
│   └── styles.py              # Light + dark theme CSS and reusable UI components
├── docs/
│   └── SWAGGER_TESTING.md     # Step-by-step Swagger UI manual testing guide
├── tests/
│   └── test_api.py            # End-to-end automated pytest suite (cleans up after run)
├── uploads/                   # Auto-created runtime storage (gitignored)
│   ├── materials/             # Uploaded PDFs, Office documents, and images
│   └── videos/                # Uploaded MP4, MOV, and AVI video files
├── .env.example               # Environment variable template
├── .gitignore
├── pyproject.toml             # Pytest configuration
├── requirements.txt           # Runtime dependencies
├── requirements-dev.txt       # Runtime + test dependencies
├── run.ps1                    # One-command Windows launcher (API + Streamlit)
├── streamlit_app.py           # Streamlit entry point & sidebar navigation
└── README.md
```

---

## Architecture Overview

```text
┌───────────────────────────┐        HTTP / JSON / Multipart        ┌───────────────────────────┐
│   Streamlit Frontend      │ ───────────────────────────────────►  │   FastAPI Backend         │
│   http://127.0.0.1:8501   │ ◄───────────────────────────────────  │   http://127.0.0.1:8002   │
│   (streamlit_app.py)      │                                       │   (app/main.py + routers) │
└───────────────────────────┘                                       └─────────────┬─────────────┘
                                                                                  │
                                                                    ┌─────────────┴─────────────┐
                                                                    │                           │
                                                                    ▼                           ▼
                                                          ┌──────────────────┐       ┌──────────────────┐
                                                          │  PostgreSQL 16   │       │  uploads/        │
                                                          │  course_db       │       │  materials/      │
                                                          │  (6 tables)      │       │  videos/         │
                                                          └──────────────────┘       └──────────────────┘
```

### Database Schema

1. **`categories`** — `id`, `name` (unique), `description`
2. **`courses`** — `id`, `title`, `description`, `duration_weeks`, `category_id` (FK → `categories.id`), `is_active`
3. **`students`** — `id`, `name`, `email` (unique), `phone`, `address`, `date_of_birth`, `is_active`, `created_at`
4. **`enrollments`** — `id`, `student_id` (FK), `course_id` (FK), `enrolled_at`, `status`, `UNIQUE(student_id, course_id)`
5. **`materials`** — `id`, `course_id` (FK), `title`, `description`, `material_type`, `file_name`, `file_url`, `created_at`
6. **`material_progress`** — `id`, `student_id` (FK), `material_id` (FK, `ON DELETE CASCADE`), `status`, `started_at`, `completed_at`, `UNIQUE(student_id, material_id)`

---

## Prerequisites

- **Python 3.10+** (tested on Python 3.12)
- **PostgreSQL 14+** running locally (default port `5432`)

---

## Setup & Installation

### 1. Create the PostgreSQL database
Using `psql` or pgAdmin Query Tool:
```sql
CREATE DATABASE course_db;
```

### 2. Create and activate a virtual environment
```powershell
cd "E:\Course & student management system"
python -m venv venv
.\venv\Scripts\activate
```

### 3. Install dependencies
```powershell
pip install -r requirements-dev.txt
```
*(Use `requirements.txt` if you do not need `pytest` / `httpx`.)*

### 4. Configure environment variables
Copy `.env.example` to `.env`:
```powershell
copy .env.example .env
```
Update `DATABASE_URL` with your PostgreSQL credentials (URL-encode special characters like `@` → `%40`, `:` → `%3A`, `/` → `%2F`, `#` → `%23`):
```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/course_db
```

Optional: override the backend URL used by Streamlit:
```powershell
$env:API_BASE_URL="http://127.0.0.1:8002"
```

---

## Running the Application

### Option 1 — One command (Windows)
```powershell
.\run.ps1
```

### Option 2 — Two separate terminals
**Terminal 1 — FastAPI Backend:**
```powershell
.\venv\Scripts\uvicorn.exe app.main:app --reload --port 8002
```

**Terminal 2 — Streamlit UI:**
```powershell
.\venv\Scripts\streamlit.exe run streamlit_app.py
```

Tables are automatically created on backend startup via SQLAlchemy `Base.metadata.create_all`.

### Access URLs
- **Streamlit UI:** http://127.0.0.1:8501
- **Swagger UI (Interactive API Docs):** http://127.0.0.1:8002/docs
- **OpenAPI Schema:** http://127.0.0.1:8002/openapi.json
- **Health Check:** http://127.0.0.1:8002/

---

## API Reference

### Health & Analytics
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Health check returning API status and docs link |
| `GET` | `/dashboard/stats` | Real-time counts and breakdowns across all entities |

### Categories
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/categories` | Create a category (`409` on duplicate name) |
| `GET` | `/categories` | List all categories |
| `GET` | `/categories/{category_id}` | Get category by ID |
| `PUT` | `/categories/{category_id}` | Update category |
| `DELETE` | `/categories/{category_id}` | Delete category (`400` if linked to courses) |

### Courses
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/courses` | Create a course (`category_id` required) |
| `GET` | `/courses` | List courses (`?is_active=true&category_id=1`) |
| `GET` | `/courses/{course_id}` | Get course by ID |
| `PUT` | `/courses/{course_id}` | Update course details |
| `PATCH` | `/courses/{course_id}/activate` | Activate course |
| `PATCH` | `/courses/{course_id}/deactivate` | Deactivate course |

### Students
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/students` | Register a student (`409` on duplicate email) |
| `GET` | `/students` | List students (`?is_active=true`) |
| `GET` | `/students/{student_id}` | View student profile |
| `PUT` | `/students/{student_id}` | Update student profile |
| `PATCH` | `/students/{student_id}/activate` | Activate student |
| `PATCH` | `/students/{student_id}/deactivate` | Deactivate student |

### Enrollments
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/enrollments` | Enroll student in course (`409` on duplicate) |
| `GET` | `/students/{student_id}/courses` | List courses enrolled by a student |
| `GET` | `/courses/{course_id}/students` | List students enrolled in a course |
| `PATCH` | `/enrollments/{enrollment_id}/status` | Update status (`active`, `completed`, `dropped`) |

### Materials & Uploads
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/courses/{course_id}/materials` | Add material via `http(s)` URL or existing local file path |
| `POST` | `/courses/{course_id}/materials/upload` | Streaming multipart upload (docs/images ≤ 50 MB, videos ≤ 500 MB) |
| `GET` | `/courses/{course_id}/materials` | List materials for a course |
| `GET` | `/materials/{material_id}` | Get material metadata |
| `GET` | `/materials/{material_id}/download` | Download/stream stored or local material file |
| `PUT` | `/materials/{material_id}` | Update material metadata |
| `DELETE` | `/materials/{material_id}` | Delete material and remove managed file from `uploads/` |

### Progress Tracking
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/students/{student_id}/materials/{material_id}/progress` | Mark material `started` or `completed` |
| `GET` | `/students/{student_id}/courses/{course_id}/progress` | Course completion summary and per-material status |
| `GET` | `/students/{student_id}/progress` | Overall progress across all enrolled courses |

---

## Testing

### Automated Tests (`pytest`)
```powershell
.\venv\Scripts\pytest.exe -v
```
The test suite (`tests/test_api.py`) verifies Swagger/OpenAPI routes, category/course/student/enrollment constraints, URL validation, unsupported file rejection, chunked PDF and MP4 uploads/downloads, dashboard stats, progress auto-completion, and uploaded file cleanup. All test rows are cleaned up automatically in a `finally` block.

> **Warning:** `tests/test_api.py` runs `TRUNCATE ... RESTART IDENTITY CASCADE` against the database configured in `.env`. Do not run it against a production database with real data.

### Manual Swagger Testing
See [docs/SWAGGER_TESTING.md](docs/SWAGGER_TESTING.md) for the recommended end-to-end testing order in Swagger UI.

---

## Troubleshooting

- **`password authentication failed for user "postgres"`** — Verify the username/password in `.env` and URL-encode special characters in the password.
- **`database "course_db" does not exist`** — Create it first with `CREATE DATABASE course_db;` in PostgreSQL.
- **Port already in use (`8002` or `8501`)** — Run Uvicorn on another port (e.g., `--port 8003`) and set `$env:API_BASE_URL="http://127.0.0.1:8003"` before starting Streamlit.
- **File upload returns `404 Not Found`** — Ensure Streamlit points to the latest FastAPI backend instance (v2.0.0) exposing `/courses/{course_id}/materials/upload`.
