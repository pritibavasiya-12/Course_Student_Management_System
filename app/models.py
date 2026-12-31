"""SQLAlchemy ORM models for the Course & Student Management System."""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


def utc_now() -> datetime:
    """Return current UTC timestamp (naive) for consistent cross-DB comparisons."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    """Registered user account supporting 'admin' and normal 'user' roles."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")  # admin, user
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    student_profile = relationship("Student", back_populates="user", uselist=False)


class Category(Base):
    """Course category grouping related courses (e.g., Python, Web Dev, AI/ML)."""

    __tablename__ = "categories"

    id = Column(Integer, primary_key=True)
    name = Column(String(80), unique=True, nullable=False)
    description = Column(Text, nullable=True)

    courses = relationship("Course", back_populates="category")


class Course(Base):
    """Course record linked to a category, enrollments, and learning materials."""

    __tablename__ = "courses"

    id = Column(Integer, primary_key=True)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    duration_weeks = Column(Integer, nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    category = relationship("Category", back_populates="courses")
    enrollments = relationship(
        "Enrollment", back_populates="course", cascade="all, delete-orphan"
    )
    materials = relationship(
        "Material", back_populates="course", cascade="all, delete-orphan"
    )


class Student(Base):
    """Student profile with contact information and active status."""

    __tablename__ = "students"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=True)
    name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    phone = Column(String(30), nullable=False)
    address = Column(Text, nullable=True)
    date_of_birth = Column(Date, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    user = relationship("User", back_populates="student_profile")
    enrollments = relationship("Enrollment", back_populates="student")
    progress_records = relationship("MaterialProgress", back_populates="student")


class Enrollment(Base):
    """Join table tracking a student's enrollment in a course."""

    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("student_id", "course_id", name="uq_student_course"),
    )

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    enrolled_at = Column(DateTime, default=utc_now, nullable=False)
    status = Column(String(20), nullable=False, default="active")

    student = relationship("Student", back_populates="enrollments")
    course = relationship("Course", back_populates="enrollments")


class Material(Base):
    """Learning material attached to a course (PDF, doc, image, video, or web URL)."""

    __tablename__ = "materials"

    id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    material_type = Column(String(20), nullable=False)
    file_name = Column(String(255), nullable=True)
    file_url = Column(String(500), nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    course = relationship("Course", back_populates="materials")
    progress_records = relationship(
        "MaterialProgress", back_populates="material", cascade="all, delete-orphan"
    )


class MaterialProgress(Base):
    """Per-student completion state for an individual learning material."""

    __tablename__ = "material_progress"
    __table_args__ = (
        UniqueConstraint("student_id", "material_id", name="uq_student_material"),
    )

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    material_id = Column(
        Integer, ForeignKey("materials.id", ondelete="CASCADE"), nullable=False
    )
    status = Column(String(20), nullable=False, default="started")
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    student = relationship("Student", back_populates="progress_records")
    material = relationship("Material", back_populates="progress_records")
