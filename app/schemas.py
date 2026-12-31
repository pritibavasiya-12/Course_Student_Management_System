"""Pydantic v2 schemas defining request validation and API response formats."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ---------- Auth & Users ----------

UserRole = Literal["admin", "user"]


class UserRegister(BaseModel):
    """Data needed for public student/user registration (role is always 'user')."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=150)
    email: str = Field(
        min_length=3, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    password: str = Field(min_length=6, max_length=128)
    phone: str | None = Field(default=None, min_length=7, max_length=30)
    address: str | None = Field(default=None, max_length=1000)


class UserLogin(BaseModel):
    """Data needed to log in with email and password."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    """Public user profile returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole
    is_active: bool
    student_id: int | None = None
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access token response returned after login or registration."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ---------- Category ----------


class CategoryCreate(BaseModel):
    """Data needed to create or update a course category."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=2000)


class CategoryResponse(CategoryCreate):
    """Category data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int


# ---------- Course ----------


class CourseCreate(BaseModel):
    """Data needed to create or update a course."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=150)
    description: str = Field(min_length=1, max_length=5000)
    duration_weeks: int = Field(gt=0, le=520)
    category_id: int = Field(ge=1, le=2147483647)


class CourseResponse(CourseCreate):
    """Course data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    category: CategoryResponse | None = None


# ---------- Student ----------


class StudentCreate(BaseModel):
    """Data needed to register or update a student profile."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=150)
    email: str = Field(
        min_length=3, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    phone: str = Field(min_length=7, max_length=30)
    address: str | None = Field(default=None, max_length=1000)
    date_of_birth: date | None = None


class StudentResponse(BaseModel):
    """Student profile returned by the API (does not re-run input regexes on stored rows)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None = None
    name: str
    email: str
    phone: str
    address: str | None = None
    date_of_birth: date | None = None
    is_active: bool
    created_at: datetime


# ---------- Enrollment ----------

EnrollmentStatus = Literal["active", "completed", "dropped"]


class EnrollmentCreate(BaseModel):
    """Data needed to enroll a student in a course."""

    student_id: int = Field(ge=1, le=2147483647)
    course_id: int = Field(ge=1, le=2147483647)


class EnrollmentStatusUpdate(BaseModel):
    """Data needed to update an enrollment status."""

    status: EnrollmentStatus


class EnrollmentResponse(BaseModel):
    """Enrollment data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    course_id: int
    enrolled_at: datetime
    status: EnrollmentStatus


class EnrolledCourseResponse(EnrollmentResponse):
    """Enrollment record including nested course details."""

    course: CourseResponse


class EnrolledStudentResponse(EnrollmentResponse):
    """Enrollment record including nested student details."""

    student: StudentResponse


# ---------- Material ----------

MaterialType = Literal["pdf", "document", "image", "video", "video_link"]


class MaterialCreate(BaseModel):
    """Data needed to add or update a course learning material."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=5000)
    material_type: MaterialType
    file_name: str | None = Field(default=None, max_length=255)
    file_url: str = Field(min_length=1, max_length=500)


class MaterialResponse(MaterialCreate):
    """Learning material data returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    course_id: int
    created_at: datetime


# ---------- Progress Tracking ----------

ProgressStatus = Literal["started", "completed"]


class ProgressUpdate(BaseModel):
    """Mark a material as started or completed."""

    status: ProgressStatus


class ProgressResponse(BaseModel):
    """Single material progress record returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    student_id: int
    material_id: int
    status: ProgressStatus
    started_at: datetime | None
    completed_at: datetime | None


class MaterialProgressItem(BaseModel):
    """Progress status for one material inside a course."""

    material_id: int
    title: str
    material_type: MaterialType
    status: Literal["not_started", "started", "completed"]
    started_at: datetime | None
    completed_at: datetime | None


class CourseProgressSummary(BaseModel):
    """Aggregated progress summary for a student in one course."""

    student_id: int
    course_id: int
    course_title: str
    enrollment_status: EnrollmentStatus
    total_materials: int
    started_materials: int
    completed_materials: int
    progress_percent: float
    materials: list[MaterialProgressItem] = []
