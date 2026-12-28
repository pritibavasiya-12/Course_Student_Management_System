# Swagger UI Testing Guide

Open **http://127.0.0.1:8002/docs** in your browser.

All data is entered **dynamically** — test the endpoints in this order:

1. **Categories:** `POST /categories` → `GET /categories` → `PUT /categories/{id}`
2. **Courses:** `POST /courses` → `GET /courses` → `PUT /courses/{id}` → `DELETE /courses/{id}`
3. **Students:** `POST /students` → `GET /students` → `PUT /students/{id}`
4. **Enrollments:** `POST /enrollments` (prevents duplicates with `409`) → `GET /students/{id}/courses` → `GET /courses/{id}/students`
5. **Materials:** `POST /courses/{id}/materials` (URL/path) or `POST /courses/{id}/materials/upload` (file/video) → `GET /materials/{id}/download`
6. **Progress:** `POST /students/{id}/materials/{material_id}/progress` → `GET /students/{id}/courses/{course_id}/progress`
7. **Dashboard:** `GET /dashboard/stats`
