import uuid
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Company


def create_company(db: Session, company_name: str):

    company_name = company_name.strip()

    if not company_name:
        raise ValueError("Company name cannot be empty")

    if len(company_name) > 100:
        raise ValueError("Company name is too long")

    company = Company(
        company_id=f"company_{uuid.uuid4().hex}",
        company_name=company_name,
        status="active"
    )

    db.add(company)
    db.flush()

    return company


def list_companies(db: Session):

    statement = select(Company).order_by(
        Company.created_at.desc()
    )

    return db.scalars(statement).all()


def get_company(db: Session, company_id: str):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):

        raise ValueError("Invalid company ID")

    company = db.get(Company, company_id)

    if company is None:

        raise FileNotFoundError("Company not found")

    return company