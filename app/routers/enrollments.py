from fastapi import APIRouter, Depends, HTTPException, status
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

    if current_user.role == "student":
        if student.user_id != current_user.id and student.email != current_user.email:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Students can only enroll themselves.",
            )
    elif current_user.role == "instructor":
        if course.instructor_id is not None and course.instructor_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Instructors can only enroll students in their own courses.",
            )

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
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "student" and (
        student.user_id != current_user.id and student.email != current_user.email
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Students can only view their own enrolled courses.",
        )
    return crud.get_student_enrollments(db, student.id)


@router.get(
    "/courses/{course_id}/students",
    response_model=list[schemas.EnrolledStudentResponse],
)
def list_course_students(
    course=Depends(find_course),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    if (
        current_user.role == "instructor"
        and course.instructor_id is not None
        and course.instructor_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view students enrolled in your own courses.",
        )
    return crud.get_course_enrollments(db, course.id)


@router.patch(
    "/enrollments/{enrollment_id}/status",
    response_model=schemas.EnrollmentResponse,
)
def update_enrollment_status(
    data: schemas.EnrollmentStatusUpdate,
    enrollment=Depends(find_enrollment),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    if (
        current_user.role == "instructor"
        and enrollment.course.instructor_id is not None
        and enrollment.course.instructor_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update enrollments for your own courses.",
        )
    return crud.update_enrollment_status(db, enrollment, data.status)
