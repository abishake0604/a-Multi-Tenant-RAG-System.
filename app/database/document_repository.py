import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import Document
from app.database.company_repository import get_company


def create_document(db: Session, company_id: str):

    get_company(db, company_id)

    document = Document(
        document_id=f"doc_{uuid.uuid4().hex}",
        company_id=company_id,
        active_version=None,
        status="pending_processing"
    )

    db.add(document)
    db.flush()

    return document


def list_documents(db: Session, company_id: str):

    get_company(db, company_id)

    statement = (
        select(Document)
        .where(Document.company_id == company_id)
        .order_by(Document.created_at.desc())
    )

    return db.scalars(statement).all()


def get_document(
    db: Session,
    company_id: str,
    document_id: str
):

    get_company(db, company_id)

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    statement = select(Document).where(
        Document.company_id == company_id,
        Document.document_id == document_id
    )

    document = db.scalars(statement).one_or_none()

    if document is None:
        raise FileNotFoundError("Document not found")

    return document