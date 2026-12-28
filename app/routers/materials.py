import mimetypes
import uuid
from pathlib import Path
from urllib.parse import urlparse

import jwt
from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import crud, models, schemas, security
from ..database import get_db
from ..deps import find_course, find_material

router = APIRouter(tags=["Materials"])

BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOADS_DIR = BASE_DIR / "uploads"
MATERIALS_DIR = UPLOADS_DIR / "materials"
VIDEOS_DIR = UPLOADS_DIR / "videos"

MATERIALS_DIR.mkdir(parents=True, exist_ok=True)
VIDEOS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_DOC_EXTENSIONS = {
    ".pdf": "pdf",
    ".docx": "document",
    ".doc": "document",
    ".pptx": "document",
    ".ppt": "document",
    ".xlsx": "document",
    ".xls": "document",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".webp": "image",
    ".gif": "image",
}

ALLOWED_VIDEO_EXTENSIONS = {
    ".mp4": "video",
    ".mov": "video",
    ".avi": "video",
}

CHUNK_SIZE = 1024 * 1024  # 1 MB chunks to avoid loading large files into RAM
MAX_DOC_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB
MAX_VIDEO_SIZE_BYTES = 500 * 1024 * 1024  # 500 MB


def _ensure_course_material_write(course: models.Course, user: models.User) -> None:
    if user.role == "admin":
        return
    if user.role == "instructor" and (
        course.instructor_id is None or course.instructor_id == user.id
    ):
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Only Admins or the course Instructor can manage materials for this course.",
    )


def _ensure_course_material_read(
    db: Session, course: models.Course, user: models.User
) -> None:
    if user.role == "admin":
        return
    if user.role == "instructor":
        if course.instructor_id is None or course.instructor_id == user.id:
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Instructors can only access materials for their own courses.",
        )
    # Student: must be enrolled in this course (and not dropped)
    student = security.get_student_profile_for_user(db, user)
    if student is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Enroll in this course to access learning materials.",
        )
    enrollment = crud.get_enrollment_by_student_and_course(db, student.id, course.id)
    if enrollment is None or enrollment.status == "dropped":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Enroll in this course to access learning materials.",
        )


def _user_from_header_or_query(
    authorization: str | None = Header(default=None),
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> models.User:
    raw_token = None
    if authorization and authorization.lower().startswith("bearer "):
        raw_token = authorization.split(" ", 1)[1].strip()
    elif token:
        raw_token = token.strip()

    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(
            raw_token, security.JWT_SECRET_KEY, algorithms=[security.JWT_ALGORITHM]
        )
        user_id = int(payload.get("sub", 0))
    except (jwt.PyJWTError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.get(models.User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        )
    return user


def _validate_material_reference(file_url: str) -> None:
    """Validate that file_url is either a valid http(s) URL, upload ref, or existing local file path."""
    cleaned = file_url.strip()
    if cleaned.startswith("/uploads/"):
        return
    parsed = urlparse(cleaned)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return
    local_path = Path(cleaned)
    if local_path.is_file():
        return
    raise HTTPException(
        status_code=400,
        detail="Provide a valid http/https URL or an existing local file path.",
    )


def _remove_managed_upload(file_url: str) -> None:
    """Safely delete a file stored inside our managed uploads/ directory."""
    if not file_url or not file_url.startswith("/uploads/"):
        return
    rel = file_url.removeprefix("/uploads/").lstrip("/")
    target = (UPLOADS_DIR / rel).resolve()
    if UPLOADS_DIR.resolve() in target.parents and target.is_file():
        target.unlink(missing_ok=True)


def _resolve_material_file(file_url: str) -> Path | None:
    """Return local Path if material points to a managed upload or existing local file."""
    if file_url.startswith("/uploads/"):
        rel = file_url.removeprefix("/uploads/").lstrip("/")
        candidate = (UPLOADS_DIR / rel).resolve()
        if UPLOADS_DIR.resolve() in candidate.parents and candidate.is_file():
            return candidate
        return None
    parsed = urlparse(file_url)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return None
    candidate = Path(file_url)
    return candidate if candidate.is_file() else None


@router.post(
    "/courses/{course_id}/materials",
    response_model=schemas.MaterialResponse,
    status_code=201,
)
def add_material(
    data: schemas.MaterialCreate,
    course=Depends(find_course),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    _ensure_course_material_write(course, current_user)
    _validate_material_reference(data.file_url)
    return crud.create_material(db, course.id, data)


@router.post(
    "/courses/{course_id}/materials/upload",
    response_model=schemas.MaterialResponse,
    status_code=201,
)
async def upload_material(
    title: str = Form(..., min_length=1, max_length=150),
    description: str | None = Form(default=None),
    material_type: str | None = Form(default=None),
    file: UploadFile = File(...),
    course=Depends(find_course),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    _ensure_course_material_write(course, current_user)

    if not file.filename:
        raise HTTPException(status_code=400, detail="Uploaded file must have a filename.")

    original_name = Path(file.filename).name
    ext = Path(original_name).suffix.lower()

    if ext in ALLOWED_VIDEO_EXTENSIONS:
        detected_type = ALLOWED_VIDEO_EXTENSIONS[ext]
        target_dir = VIDEOS_DIR
        subdir = "videos"
        max_bytes = MAX_VIDEO_SIZE_BYTES
    elif ext in ALLOWED_DOC_EXTENSIONS:
        detected_type = ALLOWED_DOC_EXTENSIONS[ext]
        target_dir = MATERIALS_DIR
        subdir = "materials"
        max_bytes = MAX_DOC_SIZE_BYTES
    else:
        allowed = ", ".join(
            sorted({*ALLOWED_DOC_EXTENSIONS.keys(), *ALLOWED_VIDEO_EXTENSIONS.keys()})
        )
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {allowed}",
        )

    final_type = material_type.strip() if material_type else detected_type
    if final_type not in {"pdf", "document", "image", "video", "video_link"}:
        final_type = detected_type

    stored_name = f"{uuid.uuid4().hex}{ext}"
    destination = target_dir / stored_name

    total_written = 0
    try:
        with destination.open("wb") as out_file:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_written += len(chunk)
                if total_written > max_bytes:
                    out_file.close()
                    destination.unlink(missing_ok=True)
                    limit_mb = max_bytes // (1024 * 1024)
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds the maximum allowed size of {limit_mb} MB.",
                    )
                out_file.write(chunk)
    except HTTPException:
        raise
    except OSError as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Failed to save file: {exc}")
    finally:
        await file.close()

    if total_written == 0:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    payload = schemas.MaterialCreate(
        title=title.strip(),
        description=description.strip() if description else None,
        material_type=final_type,
        file_name=original_name,
        file_url=f"/uploads/{subdir}/{stored_name}",
    )
    return crud.create_material(db, course.id, payload)


@router.get(
    "/courses/{course_id}/materials",
    response_model=list[schemas.MaterialResponse],
)
def list_course_materials(
    course=Depends(find_course),
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_course_material_read(db, course, current_user)
    return crud.get_course_materials(db, course.id)


@router.get("/materials/{material_id}", response_model=schemas.MaterialResponse)
def view_material(
    material=Depends(find_material),
    current_user: models.User = Depends(security.get_current_user),
    db: Session = Depends(get_db),
):
    _ensure_course_material_read(db, material.course, current_user)
    return material


@router.get("/materials/{material_id}/download")
def download_material(
    material=Depends(find_material),
    current_user: models.User = Depends(_user_from_header_or_query),
    db: Session = Depends(get_db),
):
    _ensure_course_material_read(db, material.course, current_user)
    file_path = _resolve_material_file(material.file_url)
    if file_path is None:
        raise HTTPException(
            status_code=404,
            detail="No downloadable local file found for this material.",
        )
    media_type, _ = mimetypes.guess_type(material.file_name or file_path.name)
    return FileResponse(
        path=str(file_path),
        media_type=media_type or "application/octet-stream",
        filename=material.file_name or file_path.name,
    )


@router.put("/materials/{material_id}", response_model=schemas.MaterialResponse)
def update_material(
    data: schemas.MaterialCreate,
    material=Depends(find_material),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    _ensure_course_material_write(material.course, current_user)
    _validate_material_reference(data.file_url)
    return crud.update_material(db, material, data)


@router.delete("/materials/{material_id}", status_code=204)
def delete_material(
    material=Depends(find_material),
    current_user: models.User = Depends(security.require_roles("admin", "instructor")),
    db: Session = Depends(get_db),
):
    _ensure_course_material_write(material.course, current_user)
    old_url = material.file_url
    crud.delete_material(db, material)
    _remove_managed_upload(old_url)
