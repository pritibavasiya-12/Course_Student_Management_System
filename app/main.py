from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from . import auth, models
from .database import Base, engine, get_db
from .routers import (
    auth as auth_router,
    categories,
    courses,
    enrollments,
    materials,
    progress,
    students,
)


def _ensure_rbac_columns() -> None:
    """Safely add RBAC foreign-key columns to existing tables without losing data."""
    with engine.begin() as conn:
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
    # Creates missing tables and adds non-destructive RBAC columns when the server starts.
    Base.metadata.create_all(bind=engine)
    _ensure_rbac_columns()
    yield


app = FastAPI(
    title="Course & Student Management API",
    description="Modular FastAPI + PostgreSQL backend with JWT Authentication and Role-Based Access Control (Admin, Instructor, Student).",
    version="2.1.0",
    lifespan=lifespan,
)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "docs": "/docs", "auth": "jwt"}


@app.get("/dashboard/stats", tags=["Dashboard"])
def dashboard_stats(
    _user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    categories_count = db.scalar(select(func.count(models.Category.id))) or 0
    courses_count = db.scalar(select(func.count(models.Course.id))) or 0
    active_courses_count = (
        db.scalar(
            select(func.count(models.Course.id)).where(models.Course.is_active.is_(True))
        )
        or 0
    )
    students_count = db.scalar(select(func.count(models.Student.id))) or 0
    active_students_count = (
        db.scalar(
            select(func.count(models.Student.id)).where(
                models.Student.is_active.is_(True)
            )
        )
        or 0
    )
    enrollments_count = db.scalar(select(func.count(models.Enrollment.id))) or 0
    completed_enrollments_count = (
        db.scalar(
            select(func.count(models.Enrollment.id)).where(
                models.Enrollment.status == "completed"
            )
        )
        or 0
    )
    materials_count = db.scalar(select(func.count(models.Material.id))) or 0

    courses_by_category_rows = db.execute(
        select(models.Category.name, func.count(models.Course.id))
        .outerjoin(models.Course, models.Course.category_id == models.Category.id)
        .group_by(models.Category.name)
        .order_by(models.Category.name)
    ).all()

    enrollments_by_status_rows = db.execute(
        select(models.Enrollment.status, func.count(models.Enrollment.id))
        .group_by(models.Enrollment.status)
        .order_by(models.Enrollment.status)
    ).all()

    materials_by_type_rows = db.execute(
        select(models.Material.material_type, func.count(models.Material.id))
        .group_by(models.Material.material_type)
        .order_by(models.Material.material_type)
    ).all()

    return {
        "categories_count": categories_count,
        "courses_count": courses_count,
        "active_courses_count": active_courses_count,
        "students_count": students_count,
        "active_students_count": active_students_count,
        "enrollments_count": enrollments_count,
        "completed_enrollments_count": completed_enrollments_count,
        "materials_count": materials_count,
        "courses_by_category": [
            {"category": name, "count": count}
            for name, count in courses_by_category_rows
        ],
        "enrollments_by_status": [
            {"status": status, "count": count}
            for status, count in enrollments_by_status_rows
        ],
        "materials_by_type": [
            {"type": mtype, "count": count} for mtype, count in materials_by_type_rows
        ],
    }


app.include_router(auth_router.router)
app.include_router(categories.router)
app.include_router(courses.router)
app.include_router(students.router)
app.include_router(enrollments.router)
app.include_router(materials.router)
app.include_router(progress.router)
