import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import User
from app.database.company_repository import get_company
from app.auth.security import hash_password


def get_user_by_email(db: Session, email: str):

    email = email.strip().lower()

    statement = select(User).where(
        User.email == email
    )

    return db.scalars(statement).one_or_none()


def get_user_by_id(db: Session, user_id: str):

    return db.get(User, user_id)


def create_user(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    role: str,
    company_id: str | None = None
):

    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name or len(full_name) > 100:
        raise ValueError("Invalid full name")

    if not email or "@" not in email or len(email) > 255:
        raise ValueError("Invalid email address")

    if len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters"
        )

    if len(password) > 128:
        raise ValueError("Password is too long")

    if role not in {"super_admin", "company_admin"}:
        raise ValueError("Invalid user role")

    if role == "super_admin":

        if company_id is not None:
            raise ValueError(
                "Super Admin cannot belong to a company"
            )

    if role == "company_admin":

        if company_id is None:
            raise ValueError(
                "Company ID is required for Company Admin"
            )

        get_company(db, company_id)

    if get_user_by_email(db, email) is not None:
        raise ValueError("Email already registered")

    user = User(
        user_id=f"user_{uuid.uuid4().hex}",
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        company_id=company_id,
        is_active=True
    )

    db.add(user)

    db.flush()

    return user