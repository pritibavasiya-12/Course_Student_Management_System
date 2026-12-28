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


def _register_user(client: TestClient, name: str, email: str, role: str, password: str = "secret123"):
    resp = client.post(
        "/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_jwt_auth_and_rbac_permissions(client: TestClient):
    # Public health & Swagger docs work without token
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200

    # Protected endpoints require JWT
    assert client.get("/categories").status_code == 401
    assert client.get("/courses").status_code == 401
    assert client.get("/students").status_code == 401

    # Register Admin, two Instructors, and two Students dynamically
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

    # Verify JSON login & Swagger OAuth2 form /auth/token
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

    # 1. Categories RBAC: Admin can create/update/delete; Instructor & Student cannot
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

    # All authenticated roles can read categories
    assert client.get("/categories", headers=stud1_hdr).status_code == 200

    # 2. Courses RBAC:
    # Student cannot create a course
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

    # Instructor 1 creates their own course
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

    # Admin creates a second course (to test Admin delete later)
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

    # Instructor 2 cannot update Instructor 1's course (403)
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

    # Instructor 1 CAN update their own course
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

    # Student CANNOT update or delete any course (403)
    assert (
        client.put(
            f"/courses/{course1_id}",
            json={
                "title": "Student Edit",
                "description": "No",
                "duration_weeks": 1,
                "category_id": cat_id,
            },
            headers=stud1_hdr,
        ).status_code
        == 403
    )
    assert client.delete(f"/courses/{course1_id}", headers=stud1_hdr).status_code == 403

    # Instructor CANNOT delete a course (Admin only)
    assert client.delete(f"/courses/{course1_id}", headers=inst1_hdr).status_code == 403

    # Admin CAN update and delete a course
    assert (
        client.put(
            f"/courses/{course2_id}",
            json={
                "title": "Admin Course Edited",
                "description": "Updated",
                "duration_weeks": 3,
                "category_id": cat_id,
            },
            headers=admin_hdr,
        ).status_code
        == 200
    )
    assert client.delete(f"/courses/{course2_id}", headers=admin_hdr).status_code == 204

    # 3. Students RBAC:
    stud1_id = stud1_auth["user"]["student_id"]
    stud2_id = stud2_auth["user"]["student_id"]
    assert stud1_id is not None and stud2_id is not None

    # Instructor can list/manage students; Student cannot list all students or view another student
    assert client.get("/students", headers=inst1_hdr).status_code == 200
    assert client.get("/students", headers=stud1_hdr).status_code == 403
    assert client.get(f"/students/{stud1_id}", headers=stud1_hdr).status_code == 200
    assert client.get(f"/students/{stud2_id}", headers=stud1_hdr).status_code == 403

    # 4. Enrollments RBAC:
    # Student 1 cannot enroll Student 2
    assert (
        client.post(
            "/enrollments",
            json={"student_id": stud2_id, "course_id": course1_id},
            headers=stud1_hdr,
        ).status_code
        == 403
    )
    # Student 1 self-enrolls in Course 1
    enr_res = client.post(
        "/enrollments",
        json={"student_id": stud1_id, "course_id": course1_id},
        headers=stud1_hdr,
    )
    assert enr_res.status_code == 201
    # Student cannot view course roster
    assert (
        client.get(f"/courses/{course1_id}/students", headers=stud1_hdr).status_code
        == 403
    )
    # Instructor 1 can view course roster for their course
    assert (
        client.get(f"/courses/{course1_id}/students", headers=inst1_hdr).status_code
        == 200
    )

    # 5. Materials & Uploads RBAC:
    # Student cannot upload or add materials
    assert (
        client.post(
            f"/courses/{course1_id}/materials/upload",
            data={"title": "Blocked"},
            files={"file": ("x.pdf", io.BytesIO(b"%PDF"), "application/pdf")},
            headers=stud1_hdr,
        ).status_code
        == 403
    )

    # Instructor 1 uploads PDF and MP4 video
    pdf_res = client.post(
        f"/courses/{course1_id}/materials/upload",
        data={"title": "Lesson PDF"},
        files={"file": ("lesson.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
        headers=inst1_hdr,
    )
    assert pdf_res.status_code == 201
    pdf_id = pdf_res.json()["id"]

    vid_res = client.post(
        f"/courses/{course1_id}/materials/upload",
        data={"title": "Lesson Video"},
        files={"file": ("lesson.mp4", io.BytesIO(b"mp4data"), "video/mp4")},
        headers=inst1_hdr,
    )
    assert vid_res.status_code == 201
    vid_id = vid_res.json()["id"]

    # Enrolled Student 1 CAN access & download materials; non-enrolled Student 2 CANNOT (403)
    assert (
        client.get(f"/courses/{course1_id}/materials", headers=stud1_hdr).status_code
        == 200
    )
    assert (
        client.get(f"/materials/{pdf_id}/download", headers=stud1_hdr).status_code
        == 200
    )
    assert (
        client.get(f"/courses/{course1_id}/materials", headers=stud2_hdr).status_code
        == 403
    )
    assert (
        client.get(f"/materials/{pdf_id}/download", headers=stud2_hdr).status_code
        == 403
    )

    # 6. Progress RBAC:
    # Student 1 updates own progress; Student 2 gets 403
    assert (
        client.post(
            f"/students/{stud1_id}/materials/{pdf_id}/progress",
            json={"status": "completed"},
            headers=stud2_hdr,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/students/{stud1_id}/materials/{pdf_id}/progress",
            json={"status": "completed"},
            headers=stud1_hdr,
        ).status_code
        == 200
    )
    assert (
        client.post(
            f"/students/{stud1_id}/materials/{vid_id}/progress",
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

    # Cleanup uploaded files created during test
    assert client.delete(f"/materials/{pdf_id}", headers=admin_hdr).status_code == 204
    assert client.delete(f"/materials/{vid_id}", headers=admin_hdr).status_code == 204
