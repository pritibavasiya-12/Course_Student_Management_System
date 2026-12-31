"""Course enrollment endpoints (Admin full access, normal User self-enroll & own view)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import find_course, find_enrollment, find_student

router = APIRouter(tags=["Enrollments"])


@router.post("/enrollments", response_model=schemas.EnrollmentResponse, status_code=201)
def enroll_student(
    data: schemas.EnrollmentCreate,
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Enroll an active student in an active course (normal users may only enroll themselves)."""
    student = crud.get_student(db, data.student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    if not student.is_active:
        raise HTTPException(status_code=400, detail="Student is not active")

    if current_user.role != "admin":
        if student.user_id != current_user.id and student.email != current_user.email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Normal users can only enroll themselves.",
            )

    course = crud.get_course(db, data.course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    if not course.is_active:
        raise HTTPException(status_code=400, detail="Course is not available")

    existing = crud.get_enrollment_by_student_and_course(
        db, data.student_id, data.course_id
    )
    if existing is not None:
        raise HTTPException(
            status_code=409, detail="Student is already enrolled in this course"
        )

    return crud.create_enrollment(db, data)


@router.get(
    "/students/{student_id}/courses",
    response_model=list[schemas.EnrolledCourseResponse],
)
def list_student_courses(
    student=Depends(find_student),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """List paginated courses a student is enrolled in (Admin or owning User)."""
    if current_user.role != "admin" and (
        student.user_id != current_user.id and student.email != current_user.email
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own enrolled courses.",
        )
    return crud.get_student_enrollments(db, student.id, limit=limit, offset=offset)


@router.get(
    "/courses/{course_id}/students",
    response_model=list[schemas.EnrolledStudentResponse],
)
def list_course_students(
    course=Depends(find_course),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _admin: models.User = Depends(security.require_admin),
    db: Session = Depends(get_db),
):
    """List paginated students enrolled in a course (Admin only)."""
    return crud.get_course_enrollments(db, course.id, limit=limit, offset=offset)


@router.patch(
    "/enrollments/{enrollment_id}/status",
    response_model=schemas.EnrollmentResponse,
)
def update_enrollment_status(
    data: schemas.EnrollmentStatusUpdate,
    enrollment=Depends(find_enrollment),
    _admin: models.User = Depends(security.require_admin),
    db: Session = Depends(get_db),
):
    """Update enrollment status (Admin only); blocks manual 'completed' if materials remain unfinished."""
    if data.status == "completed":
        completed, total = crud.count_course_material_completion(
            db, enrollment.student_id, enrollment.course_id
        )
        if total > 0 and completed < total:
            remaining = total - completed
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Cannot mark course as completed while {remaining} of {total} "
                    "learning material(s) are unfinished."
                ),
            )
    return crud.update_enrollment_status(db, enrollment, data.status)
