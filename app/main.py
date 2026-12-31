"""FastAPI application entry point — app setup, error handlers, and router registration only."""

from fastapi import FastAPI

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

app = FastAPI(
    title="Course & Student Management API",
    description=(
        "Modular FastAPI + PostgreSQL backend with JWT authentication, "
        "Admin/User role-based access control, Alembic migrations, "
        "file-manager uploads, and clear validation error handling."
    ),
    version="2.4.0",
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
