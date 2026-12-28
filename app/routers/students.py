"""Student management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db
from ..deps import find_student

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("", response_model=schemas.StudentResponse, status_code=201)
def create_student(data: schemas.StudentCreate, db: Session = Depends(get_db)):
    """Register a new student (rejects duplicate emails)."""
    if crud.get_student_by_email(db, data.email) is not None:
        raise HTTPException(status_code=409, detail="Email already registered")
    return crud.create_student(db, data)


@router.get("", response_model=list[schemas.StudentResponse])
def list_students(
    is_active: bool | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """List paginated students with optional active-status filter."""
    return crud.get_students(db, is_active, limit=limit, offset=offset)


@router.get("/{student_id}", response_model=schemas.StudentResponse)
def view_student(student=Depends(find_student)):
    """Get a single student profile by ID."""
    return student


@router.put("/{student_id}", response_model=schemas.StudentResponse)
def update_student(
    data: schemas.StudentCreate,
    student=Depends(find_student),
    db: Session = Depends(get_db),
):
    """Update a student profile."""
    existing = crud.get_student_by_email(db, data.email)
    if existing is not None and existing.id != student.id:
        raise HTTPException(status_code=409, detail="Email already registered")
    return crud.update_student(db, student, data)


@router.patch("/{student_id}/activate", response_model=schemas.StudentResponse)
def activate_student(student=Depends(find_student), db: Session = Depends(get_db)):
    """Mark a student account as active."""
    return crud.set_student_status(db, student, True)


@router.patch("/{student_id}/deactivate", response_model=schemas.StudentResponse)
def deactivate_student(student=Depends(find_student), db: Session = Depends(get_db)):
    """Mark a student account as inactive."""
    return crud.set_student_status(db, student, False)


@router.delete("/{student_id}", status_code=204)
def delete_student(student=Depends(find_student), db: Session = Depends(get_db)):
    """Delete a student record."""
    crud.delete_student(db, student)
