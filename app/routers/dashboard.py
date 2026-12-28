"""Dashboard and analytics API endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models, security
from ..database import get_db

router = APIRouter(tags=["Dashboard"])


@router.get("/", tags=["Health"])
def health_check():
    """Return service health status and documentation link."""
    return {"status": "ok", "docs": "/docs", "auth": "jwt"}


@router.get("/dashboard/stats")
def dashboard_stats(
    _user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Return live aggregate statistics across all modules."""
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
