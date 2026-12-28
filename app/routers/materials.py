"""Course learning material endpoints — web links and chunked uploads ONLY (no arbitrary server paths)."""

import mimetypes
import uuid
from pathlib import Path
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import crud, schemas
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


def _resolve_managed_upload(file_url: str) -> Path | None:
    """Resolve ONLY paths strictly inside UPLOADS_DIR (blocks path traversal & server file reads)."""
    if not file_url or not file_url.startswith("/uploads/"):
        return None
    rel = file_url.removeprefix("/uploads/").lstrip("/\\")
    uploads_root = UPLOADS_DIR.resolve()
    candidate = (uploads_root / rel).resolve()
    if uploads_root not in candidate.parents:
        return None
    return candidate if candidate.is_file() else None


def _validate_material_reference(file_url: str) -> None:
    """Allow ONLY valid http(s) web links or existing managed uploads inside uploads/."""
    cleaned = file_url.strip()
    if cleaned.startswith("/uploads/"):
        if _resolve_managed_upload(cleaned) is None:
            raise HTTPException(
                status_code=400,
                detail="Referenced uploaded file does not exist or is invalid.",
            )
        return
    parsed = urlparse(cleaned)
    if parsed.scheme in ("http", "https") and parsed.netloc:
        return
    raise HTTPException(
        status_code=400,
        detail="Only valid http/https web links and uploaded files are allowed.",
    )


def _delete_upload_if_unused(db: Session, file_url: str) -> None:
    """Delete a managed upload file ONLY when no material record still references it."""
    if not file_url or not file_url.startswith("/uploads/"):
        return
    if crud.count_materials_using_url(db, file_url) > 0:
        return
    target = _resolve_managed_upload(file_url)
    if target is not None:
        target.unlink(missing_ok=True)


@router.post(
    "/courses/{course_id}/materials",
    response_model=schemas.MaterialResponse,
    status_code=201,
)
def add_material(
    data: schemas.MaterialCreate,
    course=Depends(find_course),
    db: Session = Depends(get_db),
):
    """Add a learning material using a web link (http/https) or managed upload reference."""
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
    db: Session = Depends(get_db),
):
    """Stream an uploaded document, image, or video file to uploads/ in 1 MB chunks."""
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
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    """List paginated learning materials for a course."""
    return crud.get_course_materials(db, course.id, limit=limit, offset=offset)


@router.get("/materials/{material_id}", response_model=schemas.MaterialResponse)
def view_material(material=Depends(find_material)):
    """Get metadata for a single learning material."""
    return material


@router.get("/materials/{material_id}/download")
def download_material(material=Depends(find_material)):
    """Download or stream an uploaded file strictly inside uploads/ (never arbitrary server paths)."""
    file_path = _resolve_managed_upload(material.file_url)
    if file_path is None:
        raise HTTPException(
            status_code=404,
            detail="No downloadable uploaded file exists for this material.",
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
    db: Session = Depends(get_db),
):
    """Update material metadata and safely delete any replaced upload no longer referenced."""
    _validate_material_reference(data.file_url)
    old_url = material.file_url
    updated = crud.update_material(db, material, data)
    if old_url != updated.file_url:
        _delete_upload_if_unused(db, old_url)
    return updated


@router.delete("/materials/{material_id}", status_code=204)
def delete_material(material=Depends(find_material), db: Session = Depends(get_db)):
    """Delete a material record and remove its uploaded file ONLY if no other record uses it."""
    old_url = material.file_url
    crud.delete_material(db, material)
    _delete_upload_if_unused(db, old_url)
