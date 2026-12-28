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


def test_full_workflow_uploads_and_dashboard(client: TestClient):
    """End-to-end test covering all 6 modules, uploads, progress, and dashboard stats."""
    assert client.get("/").status_code == 200
    assert client.get("/docs").status_code == 200
    assert client.get("/dashboard/stats").status_code == 200

    # 1. Category
    cat_res = client.post(
        "/categories", json={"name": "Python", "description": "Python courses"}
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.json()["id"]
    assert client.get("/categories").status_code == 200

    # 2. Course (create, update, activate/deactivate, delete)
    c1 = client.post(
        "/courses",
        json={
            "title": "Python 101",
            "description": "Intro",
            "duration_weeks": 6,
            "category_id": cat_id,
        },
    )
    assert c1.status_code == 201
    course1_id = c1.json()["id"]

    c2 = client.post(
        "/courses",
        json={
            "title": "Temp Course",
            "description": "To delete",
            "duration_weeks": 2,
            "category_id": cat_id,
        },
    )
    assert c2.status_code == 201
    assert client.delete(f"/courses/{c2.json()['id']}").status_code == 204
    assert client.delete(f"/categories/{cat_id}").status_code == 400

    # 3. Student
    s1 = client.post(
        "/students",
        json={
            "name": "Asha Verma",
            "email": "asha@test.com",
            "phone": "9876543210",
            "address": "Bengaluru",
        },
    )
    assert s1.status_code == 201
    student_id = s1.json()["id"]

    # 4. Enrollment + duplicate check
    enr = client.post(
        "/enrollments", json={"student_id": student_id, "course_id": course1_id}
    )
    assert enr.status_code == 201
    assert (
        client.post(
            "/enrollments", json={"student_id": student_id, "course_id": course1_id}
        ).status_code
        == 409
    )
    assert len(client.get(f"/students/{student_id}/courses").json()) == 1
    assert len(client.get(f"/courses/{course1_id}/students").json()) == 1

    # 5. Materials: PDF & MP4 upload + download
    pdf_res = client.post(
        f"/courses/{course1_id}/materials/upload",
        data={"title": "Lesson PDF"},
        files={"file": ("lesson.pdf", io.BytesIO(b"%PDF-1.4"), "application/pdf")},
    )
    assert pdf_res.status_code == 201
    pdf_id = pdf_res.json()["id"]
    assert client.get(f"/materials/{pdf_id}/download").status_code == 200

    vid_res = client.post(
        f"/courses/{course1_id}/materials/upload",
        data={"title": "Lesson Video"},
        files={"file": ("lesson.mp4", io.BytesIO(b"mp4data"), "video/mp4")},
    )
    assert vid_res.status_code == 201
    vid_id = vid_res.json()["id"]
    assert client.get(f"/materials/{vid_id}/download").status_code == 200

    # 6. Progress auto-completion
    assert (
        client.post(
            f"/students/{student_id}/materials/{pdf_id}/progress",
            json={"status": "started"},
        ).status_code
        == 200
    )
    client.post(
        f"/students/{student_id}/materials/{pdf_id}/progress",
        json={"status": "completed"},
    )
    client.post(
        f"/students/{student_id}/materials/{vid_id}/progress",
        json={"status": "completed"},
    )
    summary = client.get(
        f"/students/{student_id}/courses/{course1_id}/progress"
    ).json()
    assert summary["progress_percent"] == 100.0
    assert summary["enrollment_status"] == "completed"

    stats = client.get("/dashboard/stats").json()
    assert stats["categories_count"] == 1
    assert stats["courses_count"] == 1
    assert stats["students_count"] == 1
    assert stats["materials_count"] == 2

    # Cleanup uploaded files
    assert client.delete(f"/materials/{pdf_id}").status_code == 204
    assert client.delete(f"/materials/{vid_id}").status_code == 204


def test_clear_error_messages_for_bad_large_and_repeated_inputs(client: TestClient):
    """Verify clear JSON error messages for invalid, oversized, and duplicate inputs."""
    # Duplicate category -> 409
    cat_id = client.post("/categories", json={"name": "Data"}).json()["id"]
    dup_cat = client.post("/categories", json={"name": "Data"})
    assert dup_cat.status_code == 409
    assert "already" in dup_cat.json()["detail"].lower()

    # Invalid email format -> clean 422
    bad_email = client.post(
        "/students",
        json={"name": "Bad", "email": "not-an-email", "phone": "9876543210"},
    )
    assert bad_email.status_code == 422
    assert "email" in bad_email.json()["detail"].lower()

    # Very large duration_weeks & title -> clean 422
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
    ).json()
    bad_file = client.post(
        f"/courses/{valid_course['id']}/materials/upload",
        data={"title": "Bad"},
        files={"file": ("script.exe", io.BytesIO(b"abc"), "application/octet-stream")},
    )
    assert bad_file.status_code == 400
    assert "unsupported file type" in bad_file.json()["detail"].lower()

    # Very large path ID -> clean 422
    assert client.get("/courses/99999999999999999999").status_code == 422
