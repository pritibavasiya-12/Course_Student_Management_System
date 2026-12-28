# Swagger UI Testing Guide

Open **http://127.0.0.1:8002/docs** in your browser.

## Step 0: Authorize with JWT
1. Expand `POST /auth/register` and create an account (e.g., `role`: `"admin"`, `"instructor"`, or `"student"`).
2. Click the green **Authorize 🔒** button at the top right of Swagger UI.
3. Enter your email in **username** and your password in **password**, then click **Authorize**.
4. All requests in Swagger now include your JWT automatically!

## Testing Order
1. **Categories (`Admin`):** `POST /categories` → `GET /categories` → `PUT /categories/{id}`
2. **Courses (`Admin`/`Instructor`):** `POST /courses` → `GET /courses` → `PUT /courses/{id}` → `DELETE /courses/{id}` (`Admin` only; `403` for `Student`/`Instructor`)
3. **Students (`Admin`/`Instructor`):** `POST /students` → `GET /students` → `PUT /students/{id}`
4. **Enrollments:** `POST /enrollments` (prevents duplicates with `409`) → `GET /students/{id}/courses` → `GET /courses/{id}/students`
5. **Materials:** `POST /courses/{id}/materials` (URL/path) or `POST /courses/{id}/materials/upload` (file/video) → `GET /materials/{id}/download`
6. **Progress:** `POST /students/{id}/materials/{material_id}/progress` → `GET /students/{id}/courses/{course_id}/progress`
7. **Dashboard:** `GET /dashboard/stats`
