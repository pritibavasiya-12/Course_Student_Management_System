"""CLI helper to create or update an Admin account without public admin registration.

Usage:
    .\venv\Scripts\python.exe -m app.create_admin
"""

import getpass

from . import crud
from .database import SessionLocal


def main() -> None:
    print("=== Create / Update Admin Account ===")
    name = input("Admin Name: ").strip()
    email = input("Admin Email: ").strip().lower()
    password = getpass.getpass("Admin Password (min 6 chars): ")

    if not name or "@" not in email or len(password) < 6:
        print("Error: Provide a valid name, email, and password (at least 6 characters).")
        raise SystemExit(1)

    db = SessionLocal()
    try:
        admin = crud.create_or_update_admin(db, name=name, email=email, password=password)
        print(f"Admin account ready: {admin.name} <{admin.email}> (role={admin.role})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
