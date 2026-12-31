"""Course category management endpoints (Admin write, authenticated read)."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import find_category

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=schemas.CategoryResponse, status_code=201)
def create_category(
    data: schemas.CategoryCreate,
    _admin: models.User = Depends(security.require_admin),
    db: Session = Depends(get_db),
):
    """Create a new course category (Admin only)."""
    if crud.get_category_by_name(db, data.name) is not None:
        raise HTTPException(status_code=409, detail="Category name already exists")
    return crud.create_category(db, data)


@router.get("", response_model=list[schemas.CategoryResponse])
def list_categories(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """List paginated course categories."""
    return crud.get_categories(db, limit=limit, offset=offset)


@router.get("/{category_id}", response_model=schemas.CategoryResponse)
def view_category(
    category=Depends(find_category),
    _user: models.User = Depends(security.get_current_user),
):
    """Get a single category by ID."""
    return category


@router.put("/{category_id}", response_model=schemas.CategoryResponse)
def update_category(
    data: schemas.CategoryCreate,
    category=Depends(find_category),
    _admin: models.User = Depends(security.require_admin),
    db: Session = Depends(get_db),
):
    """Update a category's name or description (Admin only)."""
    existing = crud.get_category_by_name(db, data.name)
    if existing is not None and existing.id != category.id:
        raise HTTPException(status_code=409, detail="Category name already exists")
    return crud.update_category(db, category, data)


@router.delete("/{category_id}", status_code=204)
def delete_category(
    category=Depends(find_category),
    _admin: models.User = Depends(security.require_admin),
    db: Session = Depends(get_db),
):
    """Delete a category if no courses are linked to it (Admin only)."""
    if crud.category_has_courses(db, category.id):
        raise HTTPException(
            status_code=400,
            detail="Cannot delete category that is associated with courses",
        )
    crud.delete_category(db, category)
