"""Database CRUD operations with batched progress loading, pagination, and UTC timestamps."""

from collections import defaultdict

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from . import models, schemas, security


def _commit_or_rollback(db: Session, instance=None):
    """Commit the active transaction, rolling back to the previous state if anything fails."""
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    if instance is not None:
        db.refresh(instance)
    return instance


# ---------- Users & Auth ----------


def get_user_by_email(db: Session, email: str):
    """Fetch a user account by lowercase email."""
    return db.scalar(select(models.User).where(models.User.email == email.lower()))


def get_users(db: Session, limit: int = 50, offset: int = 0):
    """List paginated user accounts ordered by ID."""
    return db.scalars(
        select(models.User).order_by(models.User.id).limit(limit).offset(offset)
    ).all()


def create_user(db: Session, data: schemas.UserRegister) -> models.User:
    """Create a normal student user account and auto-create or link its Student profile."""
    user = models.User(
        name=data.name,
        email=data.email.lower(),
        password_hash=security.hash_password(data.password),
        role="user",
    )
    db.add(user)
    _commit_or_rollback(db, user)

    existing_student = get_student_by_email(db, user.email)
    if existing_student is not None:
        if existing_student.user_id is None:
            existing_student.user_id = user.id
            _commit_or_rollback(db, existing_student)
    else:
        student = models.Student(
            user_id=user.id,
            name=user.name,
            email=user.email,
            phone=data.phone or "0000000000",
            address=data.address,
        )
        db.add(student)
        _commit_or_rollback(db, student)

    return user


def create_or_update_admin(
    db: Session, name: str, email: str, password: str
) -> models.User:
    """Create a new Admin account or promote/reset password for an existing email."""
    normalized = email.strip().lower()
    existing = get_user_by_email(db, normalized)
    if existing is not None:
        existing.name = name.strip()
        existing.password_hash = security.hash_password(password)
        existing.role = "admin"
        existing.is_active = True
        return _commit_or_rollback(db, existing)

    admin = models.User(
        name=name.strip(),
        email=normalized,
        password_hash=security.hash_password(password),
        role="admin",
        is_active=True,
    )
    db.add(admin)
    return _commit_or_rollback(db, admin)


# ---------- Categories ----------


def create_category(db: Session, data: schemas.CategoryCreate):
    """Create and persist a new course category."""
    category = models.Category(**data.model_dump())
    db.add(category)
    return _commit_or_rollback(db, category)


def get_categories(db: Session, limit: int = 50, offset: int = 0):
    """Return paginated categories ordered by ID."""
    query = select(models.Category).order_by(models.Category.id).limit(limit).offset(offset)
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
    db: Session,
    is_active: bool | None = None,
    category_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List paginated courses with optional active-status and category filters."""
    query = (
        select(models.Course)
        .options(joinedload(models.Course.category))
        .order_by(models.Course.id)
    )
    if is_active is not None:
        query = query.where(models.Course.is_active == is_active)
    if category_id is not None:
        query = query.where(models.Course.category_id == category_id)
    return db.scalars(query.limit(limit).offset(offset)).all()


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


def get_students(
    db: Session,
    is_active: bool | None = None,
    limit: int = 50,
    offset: int = 0,
):
    """List paginated students with optional active-status filter."""
    query = select(models.Student).order_by(models.Student.id)
    if is_active is not None:
        query = query.where(models.Student.is_active == is_active)
    return db.scalars(query.limit(limit).offset(offset)).all()


def get_student(db: Session, student_id: int):
    """Fetch a single student by primary key."""
    return db.get(models.Student, student_id)


def get_student_by_email(db: Session, email: str):
    """Fetch a student by email (lowercase storage)."""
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


def get_student_enrollments(
    db: Session, student_id: int, limit: int = 50, offset: int = 0
):
    """List paginated enrollments for a student with eager-loaded courses."""
    query = (
        select(models.Enrollment)
        .options(joinedload(models.Enrollment.course).joinedload(models.Course.category))
        .where(models.Enrollment.student_id == student_id)
        .order_by(models.Enrollment.id)
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(query).all()


def get_course_enrollments(
    db: Session, course_id: int, limit: int = 50, offset: int = 0
):
    """List paginated enrollments for a course with eager-loaded students."""
    query = (
        select(models.Enrollment)
        .options(joinedload(models.Enrollment.student))
        .where(models.Enrollment.course_id == course_id)
        .order_by(models.Enrollment.id)
        .limit(limit)
        .offset(offset)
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


def count_course_material_completion(
    db: Session, student_id: int, course_id: int
) -> tuple[int, int]:
    """Return (completed_count, total_materials) for a student in a course."""
    total = (
        db.scalar(
            select(func.count(models.Material.id)).where(
                models.Material.course_id == course_id
            )
        )
        or 0
    )
    if total == 0:
        return 0, 0
    completed = (
        db.scalar(
            select(func.count(models.MaterialProgress.id))
            .join(models.Material, models.MaterialProgress.material_id == models.Material.id)
            .where(
                models.Material.course_id == course_id,
                models.MaterialProgress.student_id == student_id,
                models.MaterialProgress.status == "completed",
            )
        )
        or 0
    )
    return completed, total


# ---------- Materials ----------


def create_material(db: Session, course_id: int, data: schemas.MaterialCreate):
    """Create a learning material and reopen completed enrollments in one atomic transaction."""
    material = models.Material(course_id=course_id, **data.model_dump())
    db.add(material)
    # Adding a new material means previously completed enrollments have unfinished work.
    db.execute(
        update(models.Enrollment)
        .where(
            models.Enrollment.course_id == course_id,
            models.Enrollment.status == "completed",
        )
        .values(status="active")
    )
    return _commit_or_rollback(db, material)


def get_course_materials(
    db: Session, course_id: int, limit: int = 100, offset: int = 0
):
    """List paginated learning materials belonging to a course."""
    query = (
        select(models.Material)
        .where(models.Material.course_id == course_id)
        .order_by(models.Material.id)
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(query).all()


def get_material(db: Session, material_id: int):
    """Fetch a single learning material by primary key."""
    return db.get(models.Material, material_id)


def count_materials_using_url(
    db: Session, file_url: str, exclude_id: int | None = None
) -> int:
    """Count how many material records reference the given file_url."""
    query = select(func.count(models.Material.id)).where(
        models.Material.file_url == file_url
    )
    if exclude_id is not None:
        query = query.where(models.Material.id != exclude_id)
    return db.scalar(query) or 0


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
    """Create or update a student's progress using UTC timestamps and sync course status."""
    now = models.utc_now()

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
        completed_count, total = count_course_material_completion(
            db, student_id, material.course_id
        )
        if total > 0:
            new_status = "completed" if completed_count == total else "active"
            if enrollment.status != new_status:
                enrollment.status = new_status
                db.commit()

    return progress


def _summarize_from_maps(
    student_id: int,
    course: models.Course,
    enrollment: models.Enrollment,
    materials: list[models.Material],
    progress_map: dict[int, models.MaterialProgress],
) -> schemas.CourseProgressSummary:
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


def build_course_progress_summary(
    db: Session, student_id: int, course: models.Course, enrollment: models.Enrollment
) -> schemas.CourseProgressSummary:
    """Compute material completion summary for one student in one course."""
    materials = list(get_course_materials(db, course.id, limit=1000, offset=0))
    material_ids = [m.id for m in materials]

    progress_map: dict[int, models.MaterialProgress] = {}
    if material_ids:
        query = select(models.MaterialProgress).where(
            models.MaterialProgress.student_id == student_id,
            models.MaterialProgress.material_id.in_(material_ids),
        )
        for record in db.scalars(query).all():
            progress_map[record.material_id] = record

    return _summarize_from_maps(student_id, course, enrollment, materials, progress_map)


def build_all_course_progress_summaries(
    db: Session, student_id: int, enrollments: list[models.Enrollment]
) -> list[schemas.CourseProgressSummary]:
    """Compute progress summaries for multiple courses in just 2 batched SQL queries (no N+1)."""
    if not enrollments:
        return []

    course_ids = [e.course_id for e in enrollments]
    materials_by_course: dict[int, list[models.Material]] = defaultdict(list)
    all_material_ids: list[int] = []

    mat_rows = db.scalars(
        select(models.Material)
        .where(models.Material.course_id.in_(course_ids))
        .order_by(models.Material.id)
    ).all()
    for m in mat_rows:
        materials_by_course[m.course_id].append(m)
        all_material_ids.append(m.id)

    progress_map: dict[int, models.MaterialProgress] = {}
    if all_material_ids:
        prog_rows = db.scalars(
            select(models.MaterialProgress).where(
                models.MaterialProgress.student_id == student_id,
                models.MaterialProgress.material_id.in_(all_material_ids),
            )
        ).all()
        for p in prog_rows:
            progress_map[p.material_id] = p

    return [
        _summarize_from_maps(
            student_id,
            e.course,
            e,
            materials_by_course.get(e.course_id, []),
            progress_map,
        )
        for e in enrollments
    ]
