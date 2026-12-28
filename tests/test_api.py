import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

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


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _register_user(
    client: TestClient, name: str, email: str, role: str, password: str = "secret123"
):
    resp = client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_jwt_auth_and_rbac_permissions(client: TestClient):
    """End-to-end test covering JWT auth, RBAC permissions, uploads, and progress."""
    # Public health & Swagger docs
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200

    # Protected endpoints require JWT
    assert client.get("/categories").status_code == 401
    assert client.get("/courses").status_code == 401
    assert client.get("/students").status_code == 401
    assert client.get("/dashboard/stats").status_code == 401

    admin_auth = _register_user(client, "Admin User", "admin@test.com", "admin")
    inst1_auth = _register_user(client, "Instructor One", "inst1@test.com", "instructor")
    inst2_auth = _register_user(client, "Instructor Two", "inst2@test.com", "instructor")
    stud1_auth = _register_user(client, "Student One", "stud1@test.com", "student")
    stud2_auth = _register_user(client, "Student Two", "stud2@test.com", "student")

    admin_hdr = _auth_header(admin_auth["access_token"])
    inst1_hdr = _auth_header(inst1_auth["access_token"])
    inst2_hdr = _auth_header(inst2_auth["access_token"])
    stud1_hdr = _auth_header(stud1_auth["access_token"])
    stud2_hdr = _auth_header(stud2_auth["access_token"])

    # JSON login & Swagger OAuth2 form /auth/token
    login_res = client.post(
        "/auth/login", json={"email": "admin@test.com", "password": "secret123"}
    )
    assert login_res.status_code == 200
    assert login_res.json()["user"]["role"] == "admin"

    token_res = client.post(
        "/auth/token", data={"username": "stud1@test.com", "password": "secret123"}
    )
    assert token_res.status_code == 200
    assert "access_token" in token_res.json()

    # Categories RBAC
    assert (
        client.post("/categories", json={"name": "Python"}, headers=inst1_hdr).status_code
        == 403
    )
    assert (
        client.post("/categories", json={"name": "Python"}, headers=stud1_hdr).status_code
        == 403
    )
    cat_res = client.post(
        "/categories",
        json={"name": "Python", "description": "Python courses"},
        headers=admin_hdr,
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.json()["id"]
    assert client.get("/categories", headers=stud1_hdr).status_code == 200

    # Courses RBAC
    assert (
        client.post(
            "/courses",
            json={
                "title": "Blocked",
                "description": "No",
                "duration_weeks": 4,
                "category_id": cat_id,
            },
            headers=stud1_hdr,
        ).status_code
        == 403
    )
    c1_res = client.post(
        "/courses",
        json={
            "title": "Python 101",
            "description": "Intro",
            "duration_weeks": 6,
            "category_id": cat_id,
        },
        headers=inst1_hdr,
    )
    assert c1_res.status_code == 201
    course1_id = c1_res.json()["id"]

    c2_res = client.post(
        "/courses",
        json={
            "title": "Admin Course",
            "description": "Temp",
            "duration_weeks": 2,
            "category_id": cat_id,
        },
        headers=admin_hdr,
    )
    assert c2_res.status_code == 201
    course2_id = c2_res.json()["id"]

    # Instructor 2 cannot edit Instructor 1's course
    assert (
        client.put(
            f"/courses/{course1_id}",
            json={
                "title": "Hacked",
                "description": "No",
                "duration_weeks": 1,
                "category_id": cat_id,
            },
            headers=inst2_hdr,
        ).status_code
        == 403
    )
    # Instructor 1 can edit own course, cannot delete
    assert (
        client.put(
            f"/courses/{course1_id}",
            json={
                "title": "Python 101 Updated",
                "description": "Intro updated",
                "duration_weeks": 8,
                "category_id": cat_id,
            },
            headers=inst1_hdr,
        ).status_code
        == 200
    )
    assert client.delete(f"/courses/{course1_id}", headers=inst1_hdr).status_code == 403
    # Student cannot delete course
    assert client.delete(f"/courses/{course1_id}", headers=stud1_hdr).status_code == 403
    # Admin can delete course
    assert client.delete(f"/courses/{course2_id}", headers=admin_hdr).status_code == 204

    # Students & Enrollments RBAC
    stud1_id = stud1_auth["user"]["student_id"]
    stud2_id = stud2_auth["user"]["student_id"]
    assert client.get("/students", headers=inst1_hdr).status_code == 200
    assert client.get("/students", headers=stud1_hdr).status_code == 403
    assert client.get(f"/students/{stud1_id}", headers=stud1_hdr).status_code == 200
    assert client.get(f"/students/{stud2_id}", headers=stud1_hdr).status_code == 403

    assert (
        client.post(
            "/enrollments",
            json={"student_id": stud2_id, "course_id": course1_id},
            headers=stud1_hdr,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/enrollments",
            json={"student_id": stud1_id, "course_id": course1_id},
            headers=stud1_hdr,
        ).status_code
        == 201
    )
    assert (
        client.get(f"/courses/{course1_id}/students", headers=stud1_hdr).status_code
        == 403
    )
    assert (
        client.get(f"/courses/{course1_id}/students", headers=inst1_hdr).status_code
        == 200
    )

    # Materials & Uploads RBAC
    pdf_res = client.post(
        f"/courses/{course1_id}/materials/upload",
        data={"title": "Lesson PDF"},
        files={"file": ("lesson.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
        headers=inst1_hdr,
    )
    assert pdf_res.status_code == 201
    pdf_id = pdf_res.json()["id"]

    assert (
        client.get(f"/materials/{pdf_id}/download", headers=stud1_hdr).status_code
        == 200
    )
    assert (
        client.get(f"/materials/{pdf_id}/download", headers=stud2_hdr).status_code
        == 403
    )

    # Progress & Dashboard stats router
    assert (
        client.post(
            f"/students/{stud1_id}/materials/{pdf_id}/progress",
            json={"status": "completed"},
            headers=stud1_hdr,
        ).status_code
        == 200
    )
    summary = client.get(
        f"/students/{stud1_id}/courses/{course1_id}/progress", headers=stud1_hdr
    ).json()
    assert summary["progress_percent"] == 100.0
    assert summary["enrollment_status"] == "completed"

    stats = client.get("/dashboard/stats", headers=admin_hdr).json()
    assert stats["categories_count"] == 1
    assert stats["courses_count"] == 1
    assert stats["materials_count"] == 1

    # Cleanup uploaded file
    assert client.delete(f"/materials/{pdf_id}", headers=admin_hdr).status_code == 204


def test_clear_error_messages_for_bad_large_and_repeated_inputs(client: TestClient):
    """Verify clear JSON error messages for invalid, oversized, and duplicate inputs."""
    admin_auth = _register_user(client, "Admin", "err_admin@test.com", "admin")
    hdr = _auth_header(admin_auth["access_token"])

    # Repeated email registration -> 409
    dup_user = client.post(
        "/auth/register",
        json={"name": "Dup", "email": "err_admin@test.com", "password": "secret123"},
    )
    assert dup_user.status_code == 409
    assert "already" in dup_user.json()["detail"].lower()

    # Wrong email format -> clean 422 readable message
    bad_email = client.post(
        "/auth/register",
        json={"name": "Bad", "email": "not-an-email", "password": "secret123"},
    )
    assert bad_email.status_code == 422
    assert isinstance(bad_email.json()["detail"], str)
    assert "email" in bad_email.json()["detail"].lower()

    # Very large duration_weeks -> clean 422 readable message
    cat_id = client.post("/categories", json={"name": "Data"}, headers=hdr).json()["id"]
    dup_cat = client.post("/categories", json={"name": "Data"}, headers=hdr)
    assert dup_cat.status_code == 409

    huge_course = client.post(
        "/courses",
        json={
            "title": "X" * 500,
            "description": "Huge",
            "duration_weeks": 999999999999,
            "category_id": cat_id,
        },
        headers=hdr,
    )
    assert huge_course.status_code == 422
    assert "invalid input" in huge_course.json()["detail"].lower()
    assert "errors" in huge_course.json()
    assert len(huge_course.json()["errors"]) >= 2

    # Unsupported upload extension -> clear 400
    valid_course = client.post(
        "/courses",
        json={
            "title": "Valid Course",
            "description": "Desc",
            "duration_weeks": 4,
            "category_id": cat_id,
        },
        headers=hdr,
    ).json()
    bad_file = client.post(
        f"/courses/{valid_course['id']}/materials/upload",
        data={"title": "Bad"},
        files={"file": ("script.exe", io.BytesIO(b"abc"), "application/octet-stream")},
        headers=hdr,
    )
    assert bad_file.status_code == 400
    assert "unsupported file type" in bad_file.json()["detail"].lower()

    # Very large path ID -> clean 422 instead of DB integer overflow crash
    huge_id = client.get("/courses/99999999999999999999", headers=hdr)
    assert huge_id.status_code == 422
