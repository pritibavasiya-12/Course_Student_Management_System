# API Request & Response Examples

Base URL: `http://127.0.0.1:8002`

For protected endpoints, send the JWT header returned by `/auth/register` or `/auth/login`:

```http
Authorization: Bearer <access_token>
```

---

## 1. Register (`POST /auth/register`)

**Request:**
```json
{
  "name": "Asha Verma",
  "email": "asha@example.com",
  "password": "password123",
  "role": "student",
  "phone": "+91 9876543210",
  "address": "Bengaluru"
}
```

**Response (`201 Created`):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "name": "Asha Verma",
    "email": "asha@example.com",
    "role": "student",
    "is_active": true,
    "student_id": 1,
    "created_at": "2026-12-28T06:00:00"
  }
}
```

---

## 2. Login (`POST /auth/login`)

**Request:**
```json
{
  "email": "asha@example.com",
  "password": "password123"
}
```

**Response (`200 OK`):** Same shape as `/auth/register`.

---

## 3. Create Category (`POST /categories` — Admin only)

**Request:**
```json
{
  "name": "Python",
  "description": "Python programming courses"
}
```

**Response (`201 Created`):**
```json
{
  "id": 1,
  "name": "Python",
  "description": "Python programming courses"
}
```

---

## 4. Create Course (`POST /courses` — Admin or Instructor)

**Request:**
```json
{
  "title": "FastAPI Fundamentals",
  "description": "Build REST APIs with FastAPI and PostgreSQL",
  "duration_weeks": 6,
  "category_id": 1
}
```

**Response (`201 Created`):**
```json
{
  "id": 1,
  "title": "FastAPI Fundamentals",
  "description": "Build REST APIs with FastAPI and PostgreSQL",
  "duration_weeks": 6,
  "category_id": 1,
  "instructor_id": 2,
  "is_active": true,
  "category": {
    "id": 1,
    "name": "Python",
    "description": "Python programming courses"
  }
}
```

---

## 5. Enroll Student (`POST /enrollments`)

**Request:**
```json
{
  "student_id": 1,
  "course_id": 1
}
```

**Response (`201 Created`):**
```json
{
  "id": 1,
  "student_id": 1,
  "course_id": 1,
  "enrolled_at": "2026-12-28T06:05:00",
  "status": "active"
}
```

---

## 6. Add Material via URL (`POST /courses/1/materials` — Admin or Instructor)

**Request:**
```json
{
  "title": "FastAPI Docs",
  "description": "Official documentation",
  "material_type": "document",
  "file_name": "fastapi-docs",
  "file_url": "https://fastapi.tiangolo.com"
}
```

**Response (`201 Created`):**
```json
{
  "id": 1,
  "course_id": 1,
  "title": "FastAPI Docs",
  "description": "Official documentation",
  "material_type": "document",
  "file_name": "fastapi-docs",
  "file_url": "https://fastapi.tiangolo.com",
  "created_at": "2026-12-28T06:10:00"
}
```

---

## 7. Mark Material Progress (`POST /students/1/materials/1/progress`)

**Request:**
```json
{
  "status": "completed"
}
```

**Response (`200 OK`):**
```json
{
  "id": 1,
  "student_id": 1,
  "material_id": 1,
  "status": "completed",
  "started_at": "2026-12-28T06:15:00",
  "completed_at": "2026-12-28T06:15:00"
}
```

---

## 8. Dashboard Stats (`GET /dashboard/stats`)

**Response (`200 OK`):**
```json
{
  "categories_count": 1,
  "courses_count": 1,
  "active_courses_count": 1,
  "students_count": 1,
  "active_students_count": 1,
  "enrollments_count": 1,
  "completed_enrollments_count": 1,
  "materials_count": 1,
  "courses_by_category": [{"category": "Python", "count": 1}],
  "enrollments_by_status": [{"status": "completed", "count": 1}],
  "materials_by_type": [{"type": "document", "count": 1}]
}
```

---

## 9. Common Error Responses

| Case | Status | Example Response |
|---|---|---|
| Missing/invalid JWT | `401` | `{"detail": "Invalid or expired authentication token. Please sign in again."}` |
| Role denied (e.g., Student deleting course) | `403` | `{"detail": "Access denied. Required role: admin. Your role: student."}` |
| Duplicate email / category / enrollment | `409` | `{"detail": "Category name already exists"}` |
| Very large / invalid field value | `422` | `{"detail": "Invalid input: duration_weeks: Input should be less than or equal to 520", "errors": [...]}` |
| Unsupported upload extension | `400` | `{"detail": "Unsupported file type '.exe'. Allowed: ..."}` |
