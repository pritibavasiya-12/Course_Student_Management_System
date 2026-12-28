# System Design & Architecture Guide

## 1. Why `app/` and `app/routers/` Are Separate (Single Source of Truth)

Every piece of logic lives in **exactly one place** — nothing is duplicated:

| Folder / File | Single Responsibility |
|---|---|
| `app/main.py` | App setup only: FastAPI instance, lifespan, global error handlers, router registration |
| `app/database.py` | PostgreSQL connection engine & per-request session dependency (`get_db`) |
| `app/models.py` | SQLAlchemy ORM table definitions & constraints |
| `app/schemas.py` | Pydantic input validation & response serialization |
| `app/crud.py` | Database queries and business operations |
| `app/deps.py` | Shared 404 lookup dependencies (`find_course`, `find_student`, etc.) |
| `app/errors.py` | Global exception handlers converting errors into clear JSON messages |
| `app/routers/*.py` | HTTP routes **only** — each file delegates validation to `schemas.py` and DB work to `crud.py` |

---

## 2. Data Integrity & Error Handling

- **Input validation (`app/schemas.py`):** Length caps (`max_length`), numeric bounds (`duration_weeks <= 520`, `id <= 2147483647`), email format regex, and `Literal` enums prevent malformed or huge inputs before touching PostgreSQL.
- **Database constraints (`app/models.py`):** Unique constraints on `categories.name`, `students.email`, `(student_id, course_id)`, and `(student_id, material_id)` prevent duplicates even under concurrent requests.
- **Global handlers (`app/errors.py`):** Converts `RequestValidationError`, `IntegrityError`, `DataError`, and unexpected exceptions into consistent JSON responses without crashing or leaking stack traces.
- **Transaction Rollback (`app/database.py`, `app/crud.py`):** `get_db()` automatically calls `db.rollback()` when any exception occurs during a request, and `_commit_or_rollback()` ensures multi-step writes (such as adding a material and reopening completed enrollments) succeed or revert together as one atomic unit.

---

## 3. File & Video Uploads

- Uploaded files are streamed in **1 MB chunks** (`app/routers/materials.py`) directly to `uploads/materials/` (max 50 MB) or `uploads/videos/` (max 500 MB) so large videos do not exhaust server RAM.
- File extensions are strictly allow-listed.
- `GET /materials/{id}/download` uses `FileResponse`, which natively supports HTTP Range requests for video seeking in browsers and Streamlit's `st.video`.
- Deleting a material also deletes its managed file from `uploads/`.

---

## 4. Development Considerations

- **Secrets:** Never commit `.env` to Git.
- **Database changes:** Always use Alembic (`docs/ALEMBIC_GUIDE.md`) for schema changes instead of dropping tables.
- **Testing:** `tests/test_api.py` uses an isolated in-memory SQLite database via `app.dependency_overrides[get_db]`, so running `pytest` never modifies your real PostgreSQL records.
