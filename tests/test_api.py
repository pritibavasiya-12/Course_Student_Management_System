import io
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.routers.materials import UPLOADS_DIR

TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=TEST_ENGINE)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client():
    Base.metadata.create_all(bind=TEST_ENGINE)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=TEST_ENGINE)


def _upload_path(file_url: str) -> Path:
    rel = file_url.removeprefix("/uploads/").lstrip("/\\")
    return (UPLOADS_DIR / rel).resolve()


def test_materials_security_and_file_lifecycle(client: TestClient):
    """Verify arbitrary server paths are rejected, shared files stay safe, and replaced files are cleaned up."""
    cat_id = client.post("/categories", json={"name": "SecCat"}).json()["id"]
    course_id = client.post(
        "/courses",
        json={
            "title": "Security",
            "description": "Desc",
            "duration_weeks": 4,
            "category_id": cat_id,
        },
    ).json()["id"]

    # Local server paths & path traversal must be rejected
    assert (
        client.post(
            f"/courses/{course_id}/materials",
            json={
                "title": "Leak",
                "material_type": "document",
                "file_url": str(Path(__file__).resolve()),
            },
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/courses/{course_id}/materials",
            json={
                "title": "Traversal",
                "material_type": "document",
                "file_url": "/uploads/../.env",
            },
        ).status_code
        == 400
    )

    # Valid upload -> create second record pointing to SAME uploaded file
    m1 = client.post(
        f"/courses/{course_id}/materials/upload",
        data={"title": "Shared PDF"},
        files={"file": ("shared.pdf", io.BytesIO(b"%PDF-1.4 data"), "application/pdf")},
    )
    assert m1.status_code == 201
    m1_id = m1.json()["id"]
    shared_url = m1.json()["file_url"]
    disk_path = _upload_path(shared_url)
    assert disk_path.is_file()

    m2 = client.post(
        f"/courses/{course_id}/materials",
        json={
            "title": "Shared Copy",
            "material_type": "pdf",
            "file_name": "shared.pdf",
            "file_url": shared_url,
        },
    )
    assert m2.status_code == 201
    m2_id = m2.json()["id"]

    # Deleting m1 must NOT delete disk file while m2 still references it
    assert client.delete(f"/materials/{m1_id}").status_code == 204
    assert disk_path.is_file()
    assert client.get(f"/materials/{m2_id}/download").status_code == 200

    # Replacing m2's file_url with a web link MUST clean up the now-unreferenced upload
    upd = client.put(
        f"/materials/{m2_id}",
        json={
            "title": "Replaced with URL",
            "material_type": "document",
            "file_url": "https://example.com/notes.pdf",
        },
    )
    assert upd.status_code == 200
    assert not disk_path.exists()


def test_enrollment_progress_utc_and_pagination(client: TestClient):
    """Verify completion guard, new-material reopen, dropped block, matching UTC times, and pagination."""
    cat_id = client.post("/categories", json={"name": "Prog"}).json()["id"]
    course_id = client.post(
        "/courses",
        json={
            "title": "Course A",
            "description": "Desc",
            "duration_weeks": 4,
            "category_id": cat_id,
        },
    ).json()["id"]

    # Create multiple students & verify pagination (limit/offset)
    student_ids = []
    for i in range(3):
        s = client.post(
            "/students",
            json={
                "name": f"Student {i}",
                "email": f"s{i}@test.com",
                "phone": "9876543210",
                "date_of_birth": "1998-05-14",
            },
        )
        assert s.status_code == 201
        student_ids.append(s.json()["id"])

    page1 = client.get("/students", params={"limit": 2, "offset": 0}).json()
    page2 = client.get("/students", params={"limit": 2, "offset": 2}).json()
    assert len(page1) == 2
    assert len(page2) == 1

    # Enroll student 0
    enr = client.post(
        "/enrollments", json={"student_id": student_ids[0], "course_id": course_id}
    )
    assert enr.status_code == 201
    enr_id = enr.json()["id"]
    enrolled_at = datetime.fromisoformat(enr.json()["enrolled_at"])

    # Add material 1 -> manual completion MUST be blocked while unfinished
    m1_id = client.post(
        f"/courses/{course_id}/materials",
        json={
            "title": "M1",
            "material_type": "document",
            "file_url": "https://example.com/m1",
        },
    ).json()["id"]

    bad_complete = client.patch(
        f"/enrollments/{enr_id}/status", json={"status": "completed"}
    )
    assert bad_complete.status_code == 400
    assert "unfinished" in bad_complete.json()["detail"].lower()

    # Complete material 1 -> enrollment auto-completes & UTC timestamps match closely
    prog = client.post(
        f"/students/{student_ids[0]}/materials/{m1_id}/progress",
        json={"status": "completed"},
    )
    assert prog.status_code == 200
    completed_at = datetime.fromisoformat(prog.json()["completed_at"])
    assert abs((completed_at - enrolled_at).total_seconds()) < 30

    summary = client.get(
        f"/students/{student_ids[0]}/courses/{course_id}/progress"
    ).json()
    assert summary["enrollment_status"] == "completed"
    assert summary["progress_percent"] == 100.0

    # Adding a NEW material MUST reopen completed enrollment back to active
    client.post(
        f"/courses/{course_id}/materials",
        json={
            "title": "M2",
            "material_type": "document",
            "file_url": "https://example.com/m2",
        },
    )
    summary_after = client.get(
        f"/students/{student_ids[0]}/courses/{course_id}/progress"
    ).json()
    assert summary_after["enrollment_status"] == "active"
    assert summary_after["progress_percent"] == 50.0

    # Batched /progress endpoint supports pagination
    all_prog = client.get(
        f"/students/{student_ids[0]}/progress", params={"limit": 1, "offset": 0}
    ).json()
    assert len(all_prog) == 1

    # Dropping student blocks recording progress
    assert (
        client.patch(
            f"/enrollments/{enr_id}/status", json={"status": "dropped"}
        ).status_code
        == 200
    )
    blocked_prog = client.post(
        f"/students/{student_ids[0]}/materials/{m1_id}/progress",
        json={"status": "started"},
    )
    assert blocked_prog.status_code == 400
    assert "dropped" in blocked_prog.json()["detail"].lower()


def test_clear_error_messages(client: TestClient):
    """Verify health, dashboard router, and clear JSON error messages for bad inputs."""
    assert client.get("/").status_code == 200
    assert client.get("/dashboard/stats").status_code == 200
    cat_id = client.post("/categories", json={"name": "Data"}).json()["id"]
    dup_cat = client.post("/categories", json={"name": "Data"})
    assert dup_cat.status_code == 409

    huge_course = client.post(
        "/courses",
        json={
            "title": "X" * 500,
            "description": "Huge",
            "duration_weeks": 999999999999,
            "category_id": cat_id,
        },
    )
    assert huge_course.status_code == 422
    assert "invalid input" in huge_course.json()["detail"].lower()
    assert client.get("/courses/99999999999999999999").status_code == 422
