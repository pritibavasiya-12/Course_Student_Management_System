"""FastAPI application entry point — app setup, error handlers, and router registration only."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from .database import Base, engine
from .errors import register_exception_handlers
from .routers import (
    auth as auth_router,
    categories,
    courses,
    dashboard,
    enrollments,
    materials,
    progress,
    students,
)


def _ensure_rbac_columns() -> None:
    """Ensure RBAC columns exist when booting against an older database before Alembic."""
    with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            conn.execute(
                text(
                    "ALTER TABLE courses ADD COLUMN IF NOT EXISTS instructor_id INTEGER REFERENCES users(id)"
                )
            )
            conn.execute(
                text(
                    "ALTER TABLE students ADD COLUMN IF NOT EXISTS user_id INTEGER UNIQUE REFERENCES users(id)"
                )
            )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize missing tables on startup (use Alembic for schema changes)."""
    Base.metadata.create_all(bind=engine)
    _ensure_rbac_columns()
    yield


app = FastAPI(
    title="Course & Student Management API",
    description=(
        "Modular FastAPI + PostgreSQL backend with JWT Authentication, "
        "Role-Based Access Control (Admin, Instructor, Student), Alembic migrations, "
        "and clear validation error handling."
    ),
    version="2.2.0",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.include_router(dashboard.router)
app.include_router(auth_router.router)
app.include_router(categories.router)
app.include_router(courses.router)
app.include_router(students.router)
app.include_router(enrollments.router)
app.include_router(materials.router)
app.include_router(progress.router)
