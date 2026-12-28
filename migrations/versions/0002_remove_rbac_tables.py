"""Remove unused RBAC users table and foreign-key columns.

Revision ID: 0002_remove_rbac_tables
Revises: 0001_initial_schema
Create Date: 2026-12-28
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_remove_rbac_tables"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_constraint("students_user_id_fkey", "students", type_="foreignkey")
    op.drop_constraint("students_user_id_key", "students", type_="unique")
    op.drop_column("students", "user_id")

    op.drop_constraint("courses_instructor_id_fkey", "courses", type_="foreignkey")
    op.drop_column("courses", "instructor_id")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")


def downgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="student"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.add_column("courses", sa.Column("instructor_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "courses_instructor_id_fkey", "courses", "users", ["instructor_id"], ["id"]
    )

    op.add_column("students", sa.Column("user_id", sa.Integer(), nullable=True))
    op.create_unique_constraint("students_user_id_key", "students", ["user_id"])
    op.create_foreign_key(
        "students_user_id_fkey", "students", "users", ["user_id"], ["id"]
    )
