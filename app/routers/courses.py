"""Course management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import crud, schemas
from ..database import get_db
from ..deps import find_course

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.post("", response_model=schemas.CourseResponse, status_code=201)
def create_course(data: schemas.CourseCreate, db: Session = Depends(get_db)):
    """Create a new course linked to an existing category."""
    if crud.get_category(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return crud.create_course(db, data)


@router.get("", response_model=list[schemas.CourseResponse])
def list_courses(
    is_active: bool | None = None,
    category_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """List paginated courses with optional status and category filters."""
    return crud.get_courses(db, is_active, category_id, limit=limit, offset=offset)


@router.get("/{course_id}", response_model=schemas.CourseResponse)
def view_course(course=Depends(find_course)):
    """Get a single course by ID."""
    return course


@router.put("/{course_id}", response_model=schemas.CourseResponse)
def update_course(
    data: schemas.CourseCreate,
    course=Depends(find_course),
    db: Session = Depends(get_db),
):
    """Update a course's details."""
    if crud.get_category(db, data.category_id) is None:
        raise HTTPException(status_code=404, detail="Category not found")
    return crud.update_course(db, course, data)


@router.patch("/{course_id}/activate", response_model=schemas.CourseResponse)
def activate_course(course=Depends(find_course), db: Session = Depends(get_db)):
    """Mark a course as active."""
    return crud.set_course_status(db, course, True)


@router.patch("/{course_id}/deactivate", response_model=schemas.CourseResponse)
def deactivate_course(course=Depends(find_course), db: Session = Depends(get_db)):
    """Mark a course as inactive."""
    return crud.set_course_status(db, course, False)


@router.delete("/{course_id}", status_code=204)
def delete_course(course=Depends(find_course), db: Session = Depends(get_db)):
    """Delete a course and its cascaded enrollments/materials."""
    crud.delete_course(db, course)
