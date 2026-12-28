"""Course enrollment and roster endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db
from ..deps import find_course, find_enrollment, find_student

router = APIRouter(tags=["Enrollments"])


@router.post("/enrollments", response_model=schemas.EnrollmentResponse, status_code=201)
def enroll_student(data: schemas.EnrollmentCreate, db: Session = Depends(get_db)):
    """Enroll an active student in an active course (prevents duplicates)."""
    student = crud.get_student(db, data.student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    if not student.is_active:
        raise HTTPException(status_code=400, detail="Student is not active")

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
def list_student_courses(student=Depends(find_student), db: Session = Depends(get_db)):
    """List all courses a student is enrolled in."""
    return crud.get_student_enrollments(db, student.id)


@router.get(
    "/courses/{course_id}/students",
    response_model=list[schemas.EnrolledStudentResponse],
)
def list_course_students(course=Depends(find_course), db: Session = Depends(get_db)):
    """List all students enrolled in a course."""
    return crud.get_course_enrollments(db, course.id)


@router.patch(
    "/enrollments/{enrollment_id}/status",
    response_model=schemas.EnrollmentResponse,
)
def update_enrollment_status(
    data: schemas.EnrollmentStatusUpdate,
    enrollment=Depends(find_enrollment),
    db: Session = Depends(get_db),
):
    """Update an enrollment's status (active, completed, or dropped)."""
    return crud.update_enrollment_status(db, enrollment, data.status)
