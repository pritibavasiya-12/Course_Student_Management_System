# Swagger UI Testing Guide

Open **http://127.0.0.1:8001/docs** in your browser.

All data is entered **dynamically** — test the endpoints in this order:

## 1. Categories (`/categories`)
- `POST /categories` — Create a category (e.g., `name`, `description`).
- `GET /categories` — Verify the category appears.
- `PUT /categories/{category_id}` — Update its name/description.

## 2. Courses (`/courses`)
- `POST /courses` — Create a course using `category_id` from step 1.
- `GET /courses` — List all courses (filter with `is_active` or `category_id`).
- `PATCH /courses/{course_id}/deactivate` and `/activate` — Toggle course status.

## 3. Students (`/students`)
- `POST /students` — Register a student (duplicate email returns `409`).
- `GET /students` — View all students.
- `PUT /students/{student_id}` — Update student profile.

## 4. Enrollments (`/enrollments`)
- `POST /enrollments` — Enroll `student_id` in `course_id` (duplicate returns `409`).
- `GET /students/{student_id}/courses` — View courses for that student.
- `GET /courses/{course_id}/students` — View students in that course.
- `PATCH /enrollments/{enrollment_id}/status` — Set `active`, `completed`, or `dropped`.

## 5. Materials (`/courses/{course_id}/materials`, `/materials/{material_id}`)
- `POST /courses/{course_id}/materials` — Add `pdf`, `document`, or `video_link`.
- `GET /courses/{course_id}/materials` — List materials.
- `PUT /materials/{material_id}` — Update material details.
- `DELETE /materials/{material_id}` — Remove a material.

## 6. Progress (`/students/{student_id}/materials/{material_id}/progress`)
- `POST /students/{student_id}/materials/{material_id}/progress` — Send `{"status": "started"}` or `{"status": "completed"}`.
- `GET /students/{student_id}/courses/{course_id}/progress` — Check completion `%`.
- `GET /students/{student_id}/progress` — View progress across all enrolled courses.

When all materials in a course are marked `completed`, the enrollment status automatically updates to `completed`.
