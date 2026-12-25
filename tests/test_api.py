import io

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.database import engine
from app.main import app

client = TestClient(app)


def _cleanup_all():
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE TABLE material_progress, materials, enrollments, courses, students, categories RESTART IDENTITY CASCADE"
            )
        )


def test_full_workflow_uploads_and_swagger():
    _cleanup_all()
    try:
        # Swagger & health
        assert client.get("/").status_code == 200
        assert client.get("/docs").status_code == 200
        assert client.get("/dashboard/stats").status_code == 200

        openapi = client.get("/openapi.json").json()
        assert "/categories" in openapi["paths"]
        assert "/courses" in openapi["paths"]
        assert "/students" in openapi["paths"]
        assert "/enrollments" in openapi["paths"]
        assert "/courses/{course_id}/materials/upload" in openapi["paths"]
        assert "/materials/{material_id}/download" in openapi["paths"]
        assert "/dashboard/stats" in openapi["paths"]

        # 1. Category
        r = client.post("/categories", json={"name": "TestCat", "description": "Temp"})
        assert r.status_code == 201
        cat_id = r.json()["id"]
        assert client.post("/categories", json={"name": "TestCat"}).status_code == 409

        # 2. Course
        r = client.post(
            "/courses",
            json={
                "title": "Test Course",
                "description": "Course desc",
                "duration_weeks": 6,
                "category_id": cat_id,
            },
        )
        assert r.status_code == 201
        course_id = r.json()["id"]

        # Cannot delete category with courses
        assert client.delete(f"/categories/{cat_id}").status_code == 400

        # 3. Student
        r = client.post(
            "/students",
            json={
                "name": "Test Student",
                "email": "student@example.com",
                "phone": "9876543210",
                "address": "Test City",
            },
        )
        assert r.status_code == 201
        student_id = r.json()["id"]
        assert (
            client.post(
                "/students",
                json={
                    "name": "Dup",
                    "email": "student@example.com",
                    "phone": "1234567890",
                },
            ).status_code
            == 409
        )

        # 4. Enrollment + duplicate prevention
        r = client.post(
            "/enrollments",
            json={"student_id": student_id, "course_id": course_id},
        )
        assert r.status_code == 201
        assert (
            client.post(
                "/enrollments",
                json={"student_id": student_id, "course_id": course_id},
            ).status_code
            == 409
        )

        # 5. Materials: URL validation, direct PDF upload, direct MP4 video upload
        bad_url = client.post(
            f"/courses/{course_id}/materials",
            json={
                "title": "Bad",
                "material_type": "pdf",
                "file_url": "not_a_url_or_existing_file",
            },
        )
        assert bad_url.status_code == 400

        bad_ext = client.post(
            f"/courses/{course_id}/materials/upload",
            data={"title": "Bad Exe"},
            files={"file": ("malware.exe", io.BytesIO(b"123"), "application/octet-stream")},
        )
        assert bad_ext.status_code == 400

        pdf_upload = client.post(
            f"/courses/{course_id}/materials/upload",
            data={"title": "Uploaded PDF", "description": "Notes"},
            files={"file": ("notes.pdf", io.BytesIO(b"%PDF-1.4 fake"), "application/pdf")},
        )
        assert pdf_upload.status_code == 201
        pdf_id = pdf_upload.json()["id"]
        assert pdf_upload.json()["material_type"] == "pdf"
        assert client.get(f"/materials/{pdf_id}/download").status_code == 200

        vid_upload = client.post(
            f"/courses/{course_id}/materials/upload",
            data={"title": "Uploaded Video"},
            files={"file": ("lecture.mp4", io.BytesIO(b"fake mp4 bytes"), "video/mp4")},
        )
        assert vid_upload.status_code == 201
        vid_id = vid_upload.json()["id"]
        assert vid_upload.json()["material_type"] == "video"
        assert client.get(f"/materials/{vid_id}/download").status_code == 200

        # Dashboard stats reflects real data
        stats = client.get("/dashboard/stats").json()
        assert stats["categories_count"] == 1
        assert stats["courses_count"] == 1
        assert stats["students_count"] == 1
        assert stats["enrollments_count"] == 1
        assert stats["materials_count"] == 2

        # 6. Progress tracking (auto-completes enrollment)
        client.post(
            f"/students/{student_id}/materials/{pdf_id}/progress",
            json={"status": "started"},
        )
        summary = client.get(
            f"/students/{student_id}/courses/{course_id}/progress"
        ).json()
        assert summary["started_materials"] == 1
        assert summary["enrollment_status"] == "active"

        client.post(
            f"/students/{student_id}/materials/{pdf_id}/progress",
            json={"status": "completed"},
        )
        client.post(
            f"/students/{student_id}/materials/{vid_id}/progress",
            json={"status": "completed"},
        )
        summary = client.get(
            f"/students/{student_id}/courses/{course_id}/progress"
        ).json()
        assert summary["progress_percent"] == 100.0
        assert summary["enrollment_status"] == "completed"

        # Deleting uploaded materials also cleans up managed files
        assert client.delete(f"/materials/{pdf_id}").status_code == 204
        assert client.delete(f"/materials/{vid_id}").status_code == 204
    finally:
        _cleanup_all()
