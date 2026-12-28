from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import find_course, find_material, find_student

router = APIRouter(tags=["Progress"])


def _ensure_student_progress_access(
    student: models.Student, user: models.User
) -> None:
    if user.role in ("admin", "instructor"):
        return
    if user.role == "student" and (
        student.user_id == user.id or student.email == user.email
    ):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Students can only access their own progress.",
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
    _ensure_student_progress_access(student, current_user)
    if (
        current_user.role == "instructor"
        and material.course.instructor_id is not None
        and material.course.instructor_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Instructors can only update progress for their own courses.",
        )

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
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_student_progress_access(student, current_user)
    if (
        current_user.role == "instructor"
        and course.instructor_id is not None
        and course.instructor_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Instructors can only view progress for their own courses.",
        )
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
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_student_progress_access(student, current_user)
    enrollments = crud.get_student_enrollments(db, student.id)
    if current_user.role == "instructor":
        enrollments = [
            e
            for e in enrollments
            if e.course.instructor_id is None
            or e.course.instructor_id == current_user.id
        ]
    return [
        crud.build_course_progress_summary(db, student.id, e.course, e)
        for e in enrollments
    ]
