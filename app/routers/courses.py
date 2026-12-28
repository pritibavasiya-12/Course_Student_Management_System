from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import find_course

router = APIRouter(prefix="/courses", tags=["Courses"])


def _ensure_course_manage_access(course: models.Course, user: models.User) -> None:
    if user.role == "admin":
        return
    if user.role == "instructor" and (
        course.instructor_id is None or course.instructor_id == user.id
    ):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to manage this course.",
    )


@router.post("", response_model=schemas.CourseResponse, status_code=201)
def create_course(
    data: schemas.CourseCreate,
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    if crud.get_category(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return crud.create_course(db, data, instructor_id=current_user.id)


@router.get("", response_model=list[schemas.CourseResponse])
def list_courses(
    is_active: bool | None = None,
    category_id: int | None = None,
    mine: bool = False,
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    instructor_filter = current_user.id if (mine and current_user.role == "instructor") else None
    if current_user.role == "student" and is_active is None:
        is_active = True
    return crud.get_courses(db, is_active, category_id, instructor_id=instructor_filter)


@router.get("/{course_id}", response_model=schemas.CourseResponse)
def view_course(
    course=Depends(find_course),
    _user: models.User = Depends(security.get_current_user),
):
    return course


@router.put("/{course_id}", response_model=schemas.CourseResponse)
def update_course(
    data: schemas.CourseCreate,
    course=Depends(find_course),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    _ensure_course_manage_access(course, current_user)
    if crud.get_category(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return crud.update_course(db, course, data)


@router.patch("/{course_id}/activate", response_model=schemas.CourseResponse)
def activate_course(
    course=Depends(find_course),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    _ensure_course_manage_access(course, current_user)
    return crud.set_course_status(db, course, True)


@router.patch("/{course_id}/deactivate", response_model=schemas.CourseResponse)
def deactivate_course(
    course=Depends(find_course),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    _ensure_course_manage_access(course, current_user)
    return crud.set_course_status(db, course, False)


@router.delete("/{course_id}", status_code=204)
def delete_course(
    course=Depends(find_course),
    _admin: models.User = Depends(security.require_roles("admin")),
    db: Session = Depends(get_db),
):
    crud.delete_course(db, course)
