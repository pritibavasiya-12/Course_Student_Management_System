"""Shared FastAPI lookup dependencies returning 404 when a record does not exist."""

from typing import Annotated

from fastapi import Depends, HTTPException, Path
from sqlalchemy.orm import Session

from . import crud
from .database import get_db

RecordId = Annotated[int, Path(ge=1, le=2147483647)]


def find_category(category_id: RecordId, db: Session = Depends(get_db)):
    """Fetch a category by ID or raise 404."""
    category = crud.get_category(db, category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return category


def find_course(course_id: RecordId, db: Session = Depends(get_db)):
    """Fetch a course by ID or raise 404."""
    course = crud.get_course(db, course_id)
    if course is None:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


def find_student(student_id: RecordId, db: Session = Depends(get_db)):
    """Fetch a student by ID or raise 404."""
    student = crud.get_student(db, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


def find_enrollment(enrollment_id: RecordId, db: Session = Depends(get_db)):
    """Fetch an enrollment by ID or raise 404."""
    enrollment = crud.get_enrollment(db, enrollment_id)
    if enrollment is None:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    return enrollment


def find_material(material_id: RecordId, db: Session = Depends(get_db)):
    """Fetch a learning material by ID or raise 404."""
    material = crud.get_material(db, material_id)
    if material is None:
        raise HTTPException(status_code=404, detail="Material not found")
    return material
