"""Student learning progress tracking endpoints with batched queries and pagination."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db
from ..deps import find_course, find_material, find_student

router = APIRouter(tags=["Progress"])


@router.post(
    "/students/{student_id}/materials/{material_id}/progress",
    response_model=schemas.ProgressResponse,
)
def update_material_progress(
    data: schemas.ProgressUpdate,
    student=Depends(find_student),
    material=Depends(find_material),
    db: Session = Depends(get_db),
):
    """Mark a learning material as started or completed (blocks dropped enrollments)."""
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
    db: Session = Depends(get_db),
):
    """Return completion summary for one student in one course."""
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
    db: Session = Depends(get_db),
):
    """Return paginated, batched progress summaries across a student's enrolled courses."""
    enrollments = list(
        crud.get_student_enrollments(db, student.id, limit=limit, offset=offset)
    )
    return crud.build_all_course_progress_summaries(db, student.id, enrollments)
