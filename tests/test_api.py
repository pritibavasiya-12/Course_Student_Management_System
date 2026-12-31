import io
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import crud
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


def _hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_student(client: TestClient, name: str, email: str, password: str = "secret123"):
    resp = client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["user"]["role"] == "user"
    return resp.json()


def _create_admin_token(client: TestClient, name: str, email: str, password: str = "secret123"):
    db = TestingSessionLocal()
    try:
        crud.create_or_update_admin(db, name=name, email=email, password=password)
    finally:
        db.close()
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    assert resp.json()["user"]["role"] == "admin"
    return resp.json()


def _upload_path(file_url: str) -> Path:
    rel = file_url.removeprefix("/uploads/").lstrip("/\\")
    return (UPLOADS_DIR / rel).resolve()


def test_jwt_auth_and_admin_user_rbac(client: TestClient):
    """Verify JWT login/register and Admin vs normal User permissions across all modules."""
    # Public health & docs
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200

    # Protected routes require JWT
    assert client.get("/categories").status_code == 401
    assert client.get("/courses").status_code == 401
    assert client.get("/students").status_code == 401
    assert client.get("/dashboard/stats").status_code == 401

    admin = _create_admin_token(client, "Admin", "admin@test.com")
    # Even if someone tries sending role="admin" to /auth/register, role is forced to "user"
    escalation = client.post(
        "/auth/register",
        json={"name": "User One", "email": "u1@test.com", "password": "secret123", "role": "admin"},
    )
    assert escalation.status_code == 201
    assert escalation.json()["user"]["role"] == "user"
    u1 = escalation.json()
    u2 = _register_student(client, "User Two", "u2@test.com")
    a_hdr = _hdr(admin["access_token"])
    u1_hdr = _hdr(u1["access_token"])
    u2_hdr = _hdr(u2["access_token"])

    # Login JSON & Swagger OAuth2 form
    assert (
        client.post(
            "/auth/login", json={"email": "admin@test.com", "password": "secret123"}
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/auth/token", data={"username": "u1@test.com", "password": "secret123"}
        ).status_code
        == 200
    )
    assert client.get("/auth/users", headers=a_hdr).status_code == 200
    assert client.get("/auth/users", headers=u1_hdr).status_code == 403

    # Categories: Admin write, User read-only
    assert client.post("/categories", json={"name": "Python"}, headers=u1_hdr).status_code == 403
    cat_id = client.post("/categories", json={"name": "Python"}, headers=a_hdr).json()["id"]
    assert client.get("/categories", headers=u1_hdr).status_code == 200

    # Courses: Admin write/delete, User read-only
    assert (
        client.post(
            "/courses",
            json={
                "title": "Blocked",
                "description": "No",
                "duration_weeks": 4,
                "category_id": cat_id,
            },
            headers=u1_hdr,
        ).status_code
        == 403
    )
    course_id = client.post(
        "/courses",
        json={
            "title": "Python 101",
            "description": "Intro",
            "duration_weeks": 6,
            "category_id": cat_id,
        },
        headers=a_hdr,
    ).json()["id"]
    assert client.delete(f"/courses/{course_id}", headers=u1_hdr).status_code == 403

    # Students & Enrollments: User owns only own profile and self-enrolls
    s1_id = u1["user"]["student_id"]
    s2_id = u2["user"]["student_id"]
    assert client.get("/students", headers=a_hdr).status_code == 200
    assert client.get("/students", headers=u1_hdr).status_code == 403
    assert client.get(f"/students/{s1_id}", headers=u1_hdr).status_code == 200
    assert client.get(f"/students/{s2_id}", headers=u1_hdr).status_code == 403

    assert (
        client.post(
            "/enrollments", json={"student_id": s2_id, "course_id": course_id}, headers=u1_hdr
        ).status_code
        == 403
    )
    enr = client.post(
        "/enrollments", json={"student_id": s1_id, "course_id": course_id}, headers=u1_hdr
    )
    assert enr.status_code == 201
    enr_id = enr.json()["id"]
    enrolled_at = datetime.fromisoformat(enr.json()["enrolled_at"])
    assert client.get(f"/courses/{course_id}/students", headers=u1_hdr).status_code == 403
    assert client.get(f"/courses/{course_id}/students", headers=a_hdr).status_code == 200

    # Materials: saved in File Manager (uploads/) with readable filename; User blocked from upload/delete
    assert (
        client.post(
            f"/courses/{course_id}/materials/upload",
            data={"title": "Blocked"},
            files={"file": ("no.pdf", io.BytesIO(b"%PDF"), "application/pdf")},
            headers=u1_hdr,
        ).status_code
        == 403
    )
    m1 = client.post(
        f"/courses/{course_id}/materials/upload",
        data={"title": "Lecture PDF"},
        files={"file": ("lecture notes.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
        headers=a_hdr,
    )
    assert m1.status_code == 201
    m1_id = m1.json()["id"]
    m1_url = m1.json()["file_url"]
    assert "lecture_notes.pdf" in m1_url
    disk_path = _upload_path(m1_url)
    assert disk_path.is_file()

    # Enrolled user can view/download; non-enrolled user gets 403
    assert client.get(f"/courses/{course_id}/materials", headers=u1_hdr).status_code == 200
    assert client.get(f"/materials/{m1_id}/download", headers=u1_hdr).status_code == 200
    assert client.get(f"/courses/{course_id}/materials", headers=u2_hdr).status_code == 403
    assert client.get(f"/materials/{m1_id}/download", headers=u2_hdr).status_code == 403

    # Shared file delete safety & replaced file cleanup
    m2 = client.post(
        f"/courses/{course_id}/materials",
        json={
            "title": "Shared Copy",
            "material_type": "pdf",
            "file_name": "lecture notes.pdf",
            "file_url": m1_url,
        },
        headers=a_hdr,
    )
    assert m2.status_code == 201
    m2_id = m2.json()["id"]
    assert client.delete(f"/materials/{m1_id}", headers=a_hdr).status_code == 204
    assert disk_path.is_file()

    # Manual completion blocked while unfinished
    assert (
        client.patch(
            f"/enrollments/{enr_id}/status", json={"status": "completed"}, headers=a_hdr
        ).status_code
        == 400
    )

    # Progress & UTC consistency
    prog = client.post(
        f"/students/{s1_id}/materials/{m2_id}/progress",
        json={"status": "completed"},
        headers=u1_hdr,
    )
    assert prog.status_code == 200
    completed_at = datetime.fromisoformat(prog.json()["completed_at"])
    assert abs((completed_at - enrolled_at).total_seconds()) < 30

    # Replace m2 with URL -> deletes orphaned file from uploads/
    assert (
        client.put(
            f"/materials/{m2_id}",
            json={
                "title": "Web Link",
                "material_type": "document",
                "file_url": "https://example.com/doc.pdf",
            },
            headers=a_hdr,
        ).status_code
        == 200
    )
    assert not disk_path.exists()

    # Dashboard stats
    stats = client.get("/dashboard/stats", headers=a_hdr).json()
    assert stats["categories_count"] == 1
    assert stats["courses_count"] == 1
    assert stats["materials_count"] == 1


def test_clear_error_messages_and_security(client: TestClient):
    """Verify clear error messages and rejection of arbitrary server paths."""
    admin = _create_admin_token(client, "Admin", "sec@test.com")
    a_hdr = _hdr(admin["access_token"])

    cat_id = client.post("/categories", json={"name": "Sec"}, headers=a_hdr).json()["id"]
    assert client.post("/categories", json={"name": "Sec"}, headers=a_hdr).status_code == 409

    course_id = client.post(
        "/courses",
        json={"title": "C", "description": "D", "duration_weeks": 4, "category_id": cat_id},
        headers=a_hdr,
    ).json()["id"]

    # Block local file path & traversal
    assert (
        client.post(
            f"/courses/{course_id}/materials",
            json={"title": "Leak", "material_type": "document", "file_url": str(Path(__file__).resolve())},
            headers=a_hdr,
        ).status_code
        == 400
    )
    assert (
        client.post(
            f"/courses/{course_id}/materials",
            json={"title": "Trav", "material_type": "document", "file_url": "/uploads/../.env"},
            headers=a_hdr,
        ).status_code
        == 400
    )
    assert client.get("/courses/99999999999999999999", headers=a_hdr).status_code == 422
