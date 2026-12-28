from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import models, schemas, security


# ---------- Users & Auth ----------


def get_user_by_email(db: Session, email: str):
    return db.scalar(select(models.User).where(models.User.email == email.lower()))


def get_users(db: Session):
    return db.scalars(select(models.User).order_by(models.User.id)).all()


def create_user(db: Session, data: schemas.UserRegister) -> models.User:
    user = models.User(
        name=data.name,
        email=data.email.lower(),
        password_hash=security.hash_password(data.password),
        role=data.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    if user.role == "student":
        existing_student = get_student_by_email(db, user.email)
        if existing_student is not None:
            if existing_student.user_id is None:
                existing_student.user_id = user.id
                db.commit()
        else:
            student = models.Student(
                user_id=user.id,
                name=user.name,
                email=user.email,
                phone=data.phone or "0000000000",
                address=data.address,
            )
            db.add(student)
            db.commit()

    return user


# ---------- Categories ----------


def create_category(db: Session, data: schemas.CategoryCreate):
    category = models.Category(**data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def get_categories(db: Session):
    query = select(models.Category).order_by(models.Category.id)
    return db.scalars(query).all()


def get_category(db: Session, category_id: int):
    return db.get(models.Category, category_id)


def get_category_by_name(db: Session, name: str):
    query = select(models.Category).where(models.Category.name == name)
    return db.scalar(query)


def update_category(
    db: Session, category: models.Category, data: schemas.CategoryCreate):
    for field, value in data.model_dump().items():
        setattr(category, field, value)
    db.commit()
    db.refresh(category)
    return category


def delete_category(db: Session, category: models.Category):
    db.delete(category)
    db.commit()


def category_has_courses(db: Session, category_id: int) -> bool:
    query = select(models.Course.id).where(models.Course.category_id == category_id)
    return db.scalar(query) is not None


# ---------- Courses ----------


def create_course(
    db: Session, data: schemas.CourseCreate, instructor_id: int | None = None
):
    course = models.Course(**data.model_dump(), instructor_id=instructor_id)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def get_courses(
    db: Session,
    is_active: bool | None = None,
    category_id: int | None = None,
    instructor_id: int | None = None,
):
    query = select(models.Course).order_by(models.Course.id)
    if is_active is not None:
        query = query.where(models.Course.is_active == is_active)
    if category_id is not None:
        query = query.where(models.Course.category_id == category_id)
    if instructor_id is not None:
        query = query.where(models.Course.instructor_id == instructor_id)
    return db.scalars(query).all()


def get_course(db: Session, course_id: int):
    return db.get(models.Course, course_id)


def update_course(db: Session, course: models.Course, data: schemas.CourseCreate):
    for field, value in data.model_dump().items():
        setattr(course, field, value)
    db.commit()
    db.refresh(course)
    return course


def set_course_status(db: Session, course: models.Course, is_active: bool):
    course.is_active = is_active
    db.commit()
    db.refresh(course)
    return course


def delete_course(db: Session, course: models.Course):
    db.delete(course)
    db.commit()


# ---------- Students ----------


def create_student(db: Session, data: schemas.StudentCreate):
    payload = data.model_dump()
    payload["email"] = payload["email"].lower()
    student = models.Student(**payload)
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


def get_students(db: Session, is_active: bool | None = None):
    query = select(models.Student).order_by(models.Student.id)
    if is_active is not None:
        query = query.where(models.Student.is_active == is_active)
    return db.scalars(query).all()


def get_student(db: Session, student_id: int):
    return db.get(models.Student, student_id)


def get_student_by_email(db: Session, email: str):
    query = select(models.Student).where(models.Student.email == email.lower())
    return db.scalar(query)


def update_student(db: Session, student: models.Student, data: schemas.StudentCreate):
    payload = data.model_dump()
    payload["email"] = payload["email"].lower()
    for field, value in payload.items():
        setattr(student, field, value)
    db.commit()
    db.refresh(student)
    return student


def set_student_status(db: Session, student: models.Student, is_active: bool):
    student.is_active = is_active
    db.commit()
    db.refresh(student)
    return student


def delete_student(db: Session, student: models.Student):
    db.delete(student)
    db.commit()


# ---------- Enrollments ----------


def get_enrollment(db: Session, enrollment_id: int):
    return db.get(models.Enrollment, enrollment_id)


def get_enrollment_by_student_and_course(
    db: Session, student_id: int, course_id: int
):
    query = select(models.Enrollment).where(
        models.Enrollment.student_id == student_id,
        models.Enrollment.course_id == course_id,
    )
    return db.scalar(query)


def create_enrollment(db: Session, data: schemas.EnrollmentCreate):
    enrollment = models.Enrollment(**data.model_dump())
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


def get_student_enrollments(db: Session, student_id: int):
    query = (
        select(models.Enrollment)
        .where(models.Enrollment.student_id == student_id)
        .order_by(models.Enrollment.id)
    )
    return db.scalars(query).all()


def get_course_enrollments(db: Session, course_id: int):
    query = (
        select(models.Enrollment)
        .where(models.Enrollment.course_id == course_id)
        .order_by(models.Enrollment.id)
    )
    return db.scalars(query).all()


def update_enrollment_status(
    db: Session, enrollment: models.Enrollment, status: str
):
    enrollment.status = status
    db.commit()
    db.refresh(enrollment)
    return enrollment


# ---------- Materials ----------


def create_material(db: Session, course_id: int, data: schemas.MaterialCreate):
    material = models.Material(course_id=course_id, **data.model_dump())
    db.add(material)
    db.commit()
    db.refresh(material)
    return material


def get_course_materials(db: Session, course_id: int):
    query = (
        select(models.Material)
        .where(models.Material.course_id == course_id)
        .order_by(models.Material.id)
    )
    return db.scalars(query).all()


def get_material(db: Session, material_id: int):
    return db.get(models.Material, material_id)


def update_material(
    db: Session, material: models.Material, data: schemas.MaterialCreate
):
    for field, value in data.model_dump().items():
        setattr(material, field, value)
    db.commit()
    db.refresh(material)
    return material


def delete_material(db: Session, material: models.Material):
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

    # Update overall course enrollment status when all materials are completed.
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
