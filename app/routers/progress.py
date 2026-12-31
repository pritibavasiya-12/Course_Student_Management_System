"""Student learning progress tracking endpoints (Admin any, normal User own only)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import find_course, find_material, find_student

router = APIRouter(tags=["Progress"])


def _ensure_progress_access(student: models.Student, user: models.User) -> None:
    if user.role == "admin":
        return
    if student.user_id == user.id or student.email == user.email:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You can only access your own learning progress.",
    )


@router.post(
    "/students/{student_id}/materials/{material_id}/progress",
    response_model=schemas.ProgressResponse,
)
def update_material_progress(
    data: schemas.ProgressUpdate,
    student=Depends(find_student),
    material=Depends(find_material),
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Mark a learning material as started or completed (blocks dropped enrollments)."""
    _ensure_progress_access(student, current_user)
    enrollment = crud.get_enrollment_by_student_and_course(
        db, student.id, material.course_id
    )
    if enrollment is None:
        raise HTTPException(
            status_code=400, detail="Student is not enrolled in this course"
        )
    if enrollment.status == "dropped":
        raise HTTPException(
            status_code=400,
            detail="Cannot record progress for a dropped enrollment.",
        )
    return crud.upsert_material_progress(
        db, student.id, material, enrollment, data.status
    )


@router.get(
    "/students/{student_id}/courses/{course_id}/progress",
    response_model=schemas.CourseProgressSummary,
)
def view_course_progress(
    student=Depends(find_student),
    course=Depends(find_course),
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Return completion summary for one student in one course."""
    _ensure_progress_access(student, current_user)
    enrollment = crud.get_enrollment_by_student_and_course(
        db, student.id, course.id
    )
    if enrollment is None:
        raise HTTPException(
            status_code=404, detail="Student is not enrolled in this course"
        )
    return crud.build_course_progress_summary(db, student.id, course, enrollment)


@router.get(
    "/students/{student_id}/progress",
    response_model=list[schemas.CourseProgressSummary],
)
def view_all_student_progress(
    student=Depends(find_student),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Return paginated, batched progress summaries across a student's enrolled courses."""
    _ensure_progress_access(student, current_user)
    enrollments = list(
        crud.get_student_enrollments(db, student.id, limit=limit, offset=offset)
    )
    return crud.build_all_course_progress_summaries(db, student.id, enrollments)
