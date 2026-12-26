"""Add an admin, or make an existing user an admin.

Usage, from the Backend folder:
    python -m uv run python -m scripts.create_admin name@example.com "Full Name"
"""

import argparse

from sqlalchemy.orm import Session

from src.database.database import get_session_factory
from src.models import User, UserRole
from src.repositories.user_repository import UserRepository


def create_admin(session: Session, email: str, full_name: str) -> str:
    users = UserRepository(session)
    user = users.get_by_email(email, include_inactive=True)
    if user is None:
        users.create(User(email=email, full_name=full_name, role=UserRole.ADMIN))
        return "Admin created. They can now sign in with this Google account."
    if not user.is_active:
        return "This account is deactivated, so nothing was changed."
    if user.role == UserRole.ADMIN:
        return "This user is already an admin."
    user.role = UserRole.ADMIN
    return "This user already existed and is now an admin."


def main() -> None:
    parser = argparse.ArgumentParser(description="Add an admin.")
    parser.add_argument("email", help="the Google account they will sign in with")
    parser.add_argument("full_name")
    args = parser.parse_args()
    email, full_name = args.email.strip(), args.full_name.strip()
    name, _, domain = email.partition("@")
    if not name or "." not in domain or " " in email:
        parser.error("that does not look like an email address")
    if not full_name:
        parser.error("the full name is empty")

    with get_session_factory().begin() as session:
        print(create_admin(session, email, full_name))


if __name__ == "__main__":
    main()
