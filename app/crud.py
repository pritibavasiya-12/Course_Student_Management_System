"""Database CRUD operations for categories, courses, students, enrollments, materials, and progress."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, schemas


# ---------- Categories ----------


def create_category(db: Session, data: schemas.CategoryCreate):
    """Create and persist a new course category."""
    category = models.Category(**data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def get_categories(db: Session):
    """Return all categories ordered by ID."""
    query = select(models.Category).order_by(models.Category.id)
    return db.scalars(query).all()


def get_category(db: Session, category_id: int):
    """Fetch a single category by primary key."""
    return db.get(models.Category, category_id)


def get_category_by_name(db: Session, name: str):
    """Fetch a category by exact name."""
    query = select(models.Category).where(models.Category.name == name)
    return db.scalar(query)


def update_category(
    db: Session, category: models.Category, data: schemas.CategoryCreate
):
    """Update fields on an existing category."""
    for field, value in data.model_dump().items():
        setattr(category, field, value)
    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, category: models.Category):
    """Delete a category record."""
    db.delete(category)
    db.commit()


def category_has_courses(db: Session, category_id: int) -> bool:
    """Return True if at least one course references this category."""
    query = select(models.Course.id).where(models.Course.category_id == category_id)
    return db.scalar(query) is not None


# ---------- Courses ----------


def create_course(db: Session, data: schemas.CourseCreate):
    """Create and persist a new course."""
    course = models.Course(**data.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def get_courses(
    db: Session, is_active: bool | None = None, category_id: int | None = None
):
    """List courses with optional active-status and category filters."""
    query = select(models.Course).order_by(models.Course.id)
    if is_active is not None:
        query = query.where(models.Course.is_active == is_active)
    if category_id is not None:
        query = query.where(models.Course.category_id == category_id)
    return db.scalars(query).all()


def get_course(db: Session, course_id: int):
    """Fetch a single course by primary key."""
    return db.get(models.Course, course_id)


def update_course(db: Session, course: models.Course, data: schemas.CourseCreate):
    """Update fields on an existing course."""
    for field, value in data.model_dump().items():
        setattr(course, field, value)
    db.commit()
    db.refresh(course)
    return course


def set_course_status(db: Session, course: models.Course, is_active: bool):
    """Activate or deactivate a course."""
    course.is_active = is_active
    db.commit()
    db.refresh(course)
    return course


def delete_course(db: Session, course: models.Course):
    """Delete a course record and cascaded enrollments/materials."""
    db.delete(course)
    db.commit()


# ---------- Students ----------


def create_student(db: Session, data: schemas.StudentCreate):
    """Create and persist a new student profile."""
    payload = data.model_dump()
    payload["email"] = payload["email"].lower()
    student = models.Student(**payload)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


def get_students(db: Session, is_active: bool | None = None):
    """List students with optional active-status filter."""
    query = select(models.Student).order_by(models.Student.id)
    if is_active is not None:
        query = query.where(models.Student.is_active == is_active)
    return db.scalars(query).all()


def get_student(db: Session, student_id: int):
    """Fetch a single student by primary key."""
    return db.get(models.Student, student_id)


def get_student_by_email(db: Session, email: str):
    """Fetch a student by email (case-insensitive via lowercase storage)."""
    query = select(models.Student).where(models.Student.email == email.lower())
    return db.scalar(query)


def update_student(db: Session, student: models.Student, data: schemas.StudentCreate):
    """Update fields on an existing student profile."""
    payload = data.model_dump()
    payload["email"] = payload["email"].lower()
    for field, value in payload.items():
        setattr(student, field, value)
    db.commit()
    db.refresh(student)
    return student


def set_student_status(db: Session, student: models.Student, is_active: bool):
    """Activate or deactivate a student."""
    student.is_active = is_active
    db.commit()
    db.refresh(student)
    return student


def delete_student(db: Session, student: models.Student):
    """Delete a student record."""
    db.delete(student)
    db.commit()


# ---------- Enrollments ----------


def get_enrollment(db: Session, enrollment_id: int):
    """Fetch an enrollment record by primary key."""
    return db.get(models.Enrollment, enrollment_id)


def get_enrollment_by_student_and_course(
    db: Session, student_id: int, course_id: int
):
    """Return the enrollment matching a student-course pair, if any."""
    query = select(models.Enrollment).where(
        models.Enrollment.student_id == student_id,
        models.Enrollment.course_id == course_id,
    )
    return db.scalar(query)


def create_enrollment(db: Session, data: schemas.EnrollmentCreate):
    """Create and persist a new enrollment."""
    enrollment = models.Enrollment(**data.model_dump())
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


def get_student_enrollments(db: Session, student_id: int):
    """List all enrollments for a student."""
    query = (
        select(models.Enrollment)
        .where(models.Enrollment.student_id == student_id)
        .order_by(models.Enrollment.id)
    )
    return db.scalars(query).all()


def get_course_enrollments(db: Session, course_id: int):
    """List all enrollments for a course."""
    query = (
        select(models.Enrollment)
        .where(models.Enrollment.course_id == course_id)
        .order_by(models.Enrollment.id)
    )
    return db.scalars(query).all()


def update_enrollment_status(
    db: Session, enrollment: models.Enrollment, status: str
):
    """Update the status of an enrollment."""
    enrollment.status = status
    db.commit()
    db.refresh(enrollment)
    return enrollment


# ---------- Materials ----------


def create_material(db: Session, course_id: int, data: schemas.MaterialCreate):
    """Create and persist a learning material linked to a course."""
    material = models.Material(course_id=course_id, **data.model_dump())
    db.add(material)
    db.commit()
    db.refresh(material)
    return material


def get_course_materials(db: Session, course_id: int):
    """List all learning materials belonging to a course."""
    query = (
        select(models.Material)
        .where(models.Material.course_id == course_id)
        .order_by(models.Material.id)
    )
    return db.scalars(query).all()


def get_material(db: Session, material_id: int):
    """Fetch a single learning material by primary key."""
    return db.get(models.Material, material_id)


def update_material(
    db: Session, material: models.Material, data: schemas.MaterialCreate
):
    """Update fields on an existing learning material."""
    for field, value in data.model_dump().items():
        setattr(material, field, value)
    db.commit()
    db.refresh(material)
    return material


def delete_material(db: Session, material: models.Material):
    """Delete a learning material record."""
    db.delete(material)
    db.commit()


# ---------- Progress Tracking ----------


def upsert_material_progress(
    db: Session,
    student_id: int,
    material: models.Material,
    enrollment: models.Enrollment,
    status: str,
):
    """Create or update a student's progress on a material and sync course completion."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    query = select(models.MaterialProgress).where(
        models.MaterialProgress.student_id == student_id,
        models.MaterialProgress.material_id == material.id,
    )
    progress = db.scalar(query)

    if progress is None:
        progress = models.MaterialProgress(
            student_id=student_id,
            material_id=material.id,
            status=status,
            started_at=now,
            completed_at=now if status == "completed" else None,
        )
        db.add(progress)
    else:
        progress.status = status
        if progress.started_at is None:
            progress.started_at = now
        progress.completed_at = now if status == "completed" else None

    db.commit()
    db.refresh(progress)

    if enrollment.status != "dropped":
        materials = get_course_materials(db, material.course_id)
        if materials:
            material_ids = [m.id for m in materials]
            completed_query = select(models.MaterialProgress.id).where(
                models.MaterialProgress.student_id == student_id,
                models.MaterialProgress.material_id.in_(material_ids),
                models.MaterialProgress.status == "completed",
            )
            completed_count = len(db.scalars(completed_query).all())
            new_status = "completed" if completed_count == len(materials) else "active"
            if enrollment.status != new_status:
                enrollment.status = new_status
                db.commit()

    return progress


def build_course_progress_summary(
    db: Session, student_id: int, course: models.Course, enrollment: models.Enrollment
) -> schemas.CourseProgressSummary:
    """Compute material completion counts, percentage, and item details for a course."""
    materials = get_course_materials(db, course.id)
    material_ids = [m.id for m in materials]

    progress_map: dict[int, models.MaterialProgress] = {}
    if material_ids:
        query = select(models.MaterialProgress).where(
            models.MaterialProgress.student_id == student_id,
            models.MaterialProgress.material_id.in_(material_ids),
        )
        for record in db.scalars(query).all():
            progress_map[record.material_id] = record

    items: list[schemas.MaterialProgressItem] = []
    started_count = 0
    completed_count = 0

    for material in materials:
        record = progress_map.get(material.id)
        if record is None:
            item_status = "not_started"
            started_at = None
            completed_at = None
        else:
            item_status = record.status
            started_at = record.started_at
            completed_at = record.completed_at
            if item_status == "started":
                started_count += 1
            elif item_status == "completed":
                completed_count += 1

        items.append(
            schemas.MaterialProgressItem(
                material_id=material.id,
                title=material.title,
                material_type=material.material_type,
                status=item_status,
                started_at=started_at,
                completed_at=completed_at,
            )
        )

    total = len(materials)
    percent = round((completed_count / total) * 100, 2) if total > 0 else 0.0

    return schemas.CourseProgressSummary(
        student_id=student_id,
        course_id=course.id,
        course_title=course.title,
        enrollment_status=enrollment.status,
        total_materials=total,
        started_materials=started_count,
        completed_materials=completed_count,
        progress_percent=percent,
        materials=items,
    )
