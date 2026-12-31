"""JWT authentication endpoints (register, login, Swagger token, profile, users list)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _build_user_response(db: Session, user: models.User) -> schemas.UserResponse:
    """Serialize a User record including its linked student_id when applicable."""
    student_id = None
    if user.role == "user":
        student = security.get_student_profile_for_user(db, user)
        if student is not None:
            student_id = student.id
    return schemas.UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        student_id=student_id,
        created_at=user.created_at,
    )


def _authenticate_user(db: Session, email: str, password: str) -> models.User:
    """Verify email/password credentials and ensure the account is active."""
    user = crud.get_user_by_email(db, email)
    if user is None or not security.verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    return user


@router.post("/register", response_model=schemas.TokenResponse, status_code=201)
def register(data: schemas.UserRegister, db: Session = Depends(get_db)):
    """Register a new Admin or normal User account and return a JWT token."""
    if crud.get_user_by_email(db, data.email) is not None:
        raise HTTPException(status_code=409, detail="Email is already registered")
    user = crud.create_user(db, data)
    token = security.create_access_token(user)
    return schemas.TokenResponse(
        access_token=token,
        user=_build_user_response(db, user),
    )


@router.post("/login", response_model=schemas.TokenResponse)
def login(data: schemas.UserLogin, db: Session = Depends(get_db)):
    """Authenticate with email and password and return a JWT access token."""
    user = _authenticate_user(db, data.email, data.password)
    token = security.create_access_token(user)
    return schemas.TokenResponse(
        access_token=token,
        user=_build_user_response(db, user),
    )


@router.post("/token", include_in_schema=False)
def login_swagger_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """OAuth2 form endpoint used by Swagger UI Authorize button."""
    user = _authenticate_user(db, form_data.username, form_data.password)
    token = security.create_access_token(user)
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", response_model=schemas.UserResponse)
def get_me(
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    """Return the currently authenticated user's profile."""
    return _build_user_response(db, current_user)


@router.get("/users", response_model=list[schemas.UserResponse])
def list_users(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _admin: models.User = Depends(security.require_admin),
    db: Session = Depends(get_db),
):
    """List all registered user accounts (Admin only)."""
    users = crud.get_users(db, limit=limit, offset=offset)
    return [_build_user_response(db, u) for u in users]
