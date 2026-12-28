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
| `app/security.py` | Password hashing (`bcrypt`), JWT signing/verification, and RBAC dependencies |
| `app/deps.py` | Shared 404 lookup dependencies (`find_course`, `find_student`, etc.) |
| `app/errors.py` | Global exception handlers converting errors into clear JSON messages |
| `app/routers/*.py` | HTTP routes **only** — each file delegates validation to `schemas.py`, auth to `security.py`, and DB work to `crud.py` |

*(Previously `app/auth.py` and `app/routers/auth.py` shared the same filename, which looked confusing. `app/auth.py` has been renamed to **`app/security.py`** so every filename is distinct and clear.)*

---

## 2. Authentication & RBAC Flow

1. User signs in via `POST /auth/login` (or Swagger UI `POST /auth/token`).
2. Server verifies password against `bcrypt` hash stored in `users.password_hash`.
3. Server signs an HS256 JWT containing `sub` (user ID), `email`, `role`, `iat`, and `exp`.
4. Client sends `Authorization: Bearer <token>` on every API call.
5. `security.get_current_user` verifies signature, expiration, and active user status.
6. `security.require_roles(...)` enforces role rules and ownership checks:
   - **Admin:** full access to all modules including `DELETE /courses/{id}` and `DELETE /students/{id}`.
   - **Instructor:** manages courses they own (`courses.instructor_id == user.id`) and students/materials/progress for those courses.
   - **Student:** accesses active catalog, self-enrolls, views/downloads materials only for enrolled courses, and manages own progress.

---

## 3. Data Integrity & Error Handling

- **Input validation (`app/schemas.py`):** Length caps (`max_length`), numeric bounds (`duration_weeks <= 520`, `id <= 2147483647`), email format regex, and `Literal` enums prevent malformed or huge inputs before touching PostgreSQL.
- **Database constraints (`app/models.py`):** Unique constraints on `users.email`, `categories.name`, `students.email`, `(student_id, course_id)`, and `(student_id, material_id)` prevent duplicates even under concurrent requests.
- **Global handlers (`app/errors.py`):** Converts `RequestValidationError`, `IntegrityError`, `DataError`, and unexpected exceptions into consistent JSON responses without crashing or leaking stack traces.

---

## 4. File & Video Uploads

- Uploaded files are streamed in **1 MB chunks** (`app/routers/materials.py`) directly to `uploads/materials/` (max 50 MB) or `uploads/videos/` (max 500 MB) so large videos do not exhaust server RAM.
- File extensions are strictly allow-listed.
- `GET /materials/{id}/download` uses `FileResponse`, which natively supports HTTP Range requests for video seeking in browsers and Streamlit's `st.video`.
- Deleting a material also deletes its managed file from `uploads/`.

---

## 5. Development Considerations

- **Secrets:** Never commit `.env` or production `JWT_SECRET_KEY` values to Git.
- **Database changes:** Always use Alembic (`docs/ALEMBIC_GUIDE.md`) for schema changes instead of dropping tables.
- **Testing:** `tests/test_api.py` uses an isolated in-memory SQLite database via `app.dependency_overrides[get_db]`, so running `pytest` never modifies your real PostgreSQL records.
