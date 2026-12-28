"""FastAPI application entry point — app setup, error handlers, and router registration only."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .database import Base, engine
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


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize missing tables on startup (use Alembic for schema changes)."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Course & Student Management API",
    description=(
        "Modular FastAPI + PostgreSQL backend with Alembic migrations, "
        "streaming file/video uploads, and clear validation error handling."
    ),
    version="2.3.0",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.include_router(dashboard.router)
app.include_router(categories.router)
app.include_router(courses.router)
app.include_router(students.router)
app.include_router(enrollments.router)
app.include_router(materials.router)
app.include_router(progress.router)
