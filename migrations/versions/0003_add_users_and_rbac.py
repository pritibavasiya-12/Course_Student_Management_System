"""Add users table and students.user_id for JWT authentication and Admin/User RBAC.

Revision ID: 0003_add_users_and_rbac
Revises: 0002_remove_rbac_tables
Create Date: 2026-12-31
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_users_and_rbac"
down_revision: Union[str, None] = "0002_remove_rbac_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=150), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.add_column("students", sa.Column("user_id", sa.Integer(), nullable=True))
    op.create_unique_constraint("students_user_id_key", "students", ["user_id"])
    op.create_foreign_key(
        "students_user_id_fkey", "students", "users", ["user_id"], ["id"]
    )


def downgrade() -> None:
    op.drop_constraint("students_user_id_fkey", "students", type_="foreignkey")
    op.drop_constraint("students_user_id_key", "students", type_="unique")
    op.drop_column("students", "user_id")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
