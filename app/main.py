"""FastAPI application entry point — app setup, error handlers, and router registration only."""

from fastapi import FastAPI

from .errors import register_exception_handlers
from .routers import (
    categories,
    courses,
    dashboard,
    enrollments,
    materials,
    progress,
    students,
)

app = FastAPI(
    title="Course & Student Management API",
    description=(
        "Modular FastAPI + PostgreSQL backend with Alembic migrations, "
        "streaming file/video uploads, transaction rollback safety, and clear error handling."
    ),
    version="2.3.0",
)

register_exception_handlers(app)

app.include_router(dashboard.router)
app.include_router(categories.router)
app.include_router(courses.router)
app.include_router(students.router)
app.include_router(enrollments.router)
app.include_router(materials.router)
app.include_router(progress.router)
