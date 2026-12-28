"""Student learning progress tracking endpoints."""

from fastapi import APIRouter, Depends, HTTPException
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
    """Mark a learning material as started or completed for an enrolled student."""
    enrollment = crud.get_enrollment_by_student_and_course(
        db, student.id, material.course_id
    )
    if enrollment is None:
        raise HTTPException(
            status_code=400, detail="Student is not enrolled in this course"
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
    student=Depends(find_student), db: Session = Depends(get_db)
):
    """Return completion summaries across all courses a student is enrolled in."""
    enrollments = crud.get_student_enrollments(db, student.id)
    return [
        crud.build_course_progress_summary(db, student.id, e.course, e)
        for e in enrollments
    ]
