from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import find_student

router = APIRouter(prefix="/students", tags=["Students"])


def _ensure_student_access(student: models.Student, user: models.User) -> None:
    if user.role in ("admin", "instructor"):
        return
    if user.role == "student" and (
        student.user_id == user.id or student.email == user.email
    ):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You can only access your own student profile.",
    )


@router.post("", response_model=schemas.StudentResponse, status_code=201)
def create_student(
    data: schemas.StudentCreate,
    _staff: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    if crud.get_student_by_email(db, data.email) is not None:
        raise HTTPException(status_code=409, detail="Email already registered")
    return crud.create_student(db, data)


@router.get("", response_model=list[schemas.StudentResponse])
def list_students(
    is_active: bool | None = None,
    _staff: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    return crud.get_students(db, is_active)


@router.get("/{student_id}", response_model=schemas.StudentResponse)
def view_student(
    student=Depends(find_student),
    current_user: models.User = Depends(security.get_current_user),
):
    _ensure_student_access(student, current_user)
    return student


@router.put("/{student_id}", response_model=schemas.StudentResponse)
def update_student(
    data: schemas.StudentCreate,
    student=Depends(find_student),
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_student_access(student, current_user)
    existing = crud.get_student_by_email(db, data.email)
    if existing is not None and existing.id != student.id:
        raise HTTPException(status_code=409, detail="Email already registered")
    return crud.update_student(db, student, data)


@router.patch("/{student_id}/activate", response_model=schemas.StudentResponse)
def activate_student(
    student=Depends(find_student),
    _staff: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    return crud.set_student_status(db, student, True)


@router.patch("/{student_id}/deactivate", response_model=schemas.StudentResponse)
def deactivate_student(
    student=Depends(find_student),
    _staff: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    return crud.set_student_status(db, student, False)


@router.delete("/{student_id}", status_code=204)
def delete_student(
    student=Depends(find_student),
    _admin: models.User = Depends(security.require_roles("admin")),
    db: Session = Depends(get_db),
):
    crud.delete_student(db, student)
