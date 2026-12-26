"""Database queries for companies, documents, versions and users.

These functions flush but never commit: the caller owns the transaction.
"""
import hashlib
import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    ChannelAccount,
    Company,
    Document,
    DocumentVersion,
    ReceivedMessage,
    User,
    utc_now,
)
from app.security import hash_password
from app.storage import validate_company_id, validate_document_id

VERSION_STATUSES = {"pending_processing", "extracted", "chunked", "indexed", "failed"}

VERSION_DETAIL_FIELDS = {
    "character_count", "chunk_count", "embedding_count", "processed_at",
    "indexed_at", "failed_stage", "failed_at", "recovered_at",
}


# Companies

def create_company(db: Session, company_name: str):
    company_name = company_name.strip()

    if not company_name:
        raise ValueError("Company name cannot be empty")
    if len(company_name) > 100:
        raise ValueError("Company name is too long")

    company = Company(
        company_id=f"company_{uuid.uuid4().hex}",
        company_name=company_name,
        status="active",
    )
    db.add(company)
    db.flush()
    return company


def list_companies(db: Session):
    return db.scalars(select(Company).order_by(Company.created_at.desc())).all()


def get_company(db: Session, company_id: str):
    validate_company_id(company_id)
    company = db.get(Company, company_id)

    if company is None:
        raise FileNotFoundError("Company not found")
    return company


# Documents (every lookup is scoped to one company)

def create_document(db: Session, company_id: str):
    get_company(db, company_id)

    document = Document(
        document_id=f"doc_{uuid.uuid4().hex}",
        company_id=company_id,
        active_version=None,
        status="pending_processing",
    )
    db.add(document)
    db.flush()
    return document


def list_documents(db: Session, company_id: str):
    get_company(db, company_id)

    return db.scalars(
        select(Document)
        .where(Document.company_id == company_id)
        .order_by(Document.created_at.desc())
    ).all()


def get_document(db: Session, company_id: str, document_id: str, lock: bool = False):
    """Fetch a document; lock=True re-reads the row and holds it until commit."""
    get_company(db, company_id)
    validate_document_id(document_id)

    statement = select(Document).where(
        Document.company_id == company_id, Document.document_id == document_id
    )
    if lock:
        statement = statement.with_for_update().execution_options(populate_existing=True)

    document = db.scalars(statement).one_or_none()

    if document is None:
        raise FileNotFoundError("Document not found")
    return document


# Document versions

def create_version(
    db: Session, company_id: str, document_id: str, original_name: str, file_type: str
):
    get_document(db, company_id, document_id, lock=True)

    latest_version = db.scalar(
        select(func.max(DocumentVersion.version))
        .where(DocumentVersion.document_id == document_id)
    )
    number = (latest_version or 0) + 1

    version = DocumentVersion(
        document_id=document_id,
        version=number,
        original_name=original_name,
        stored_name=f"v{number}{file_type}",
        file_type=file_type,
        status="pending_processing",
    )
    db.add(version)
    db.flush()
    return version


def list_versions(db: Session, company_id: str, document_id: str):
    get_document(db, company_id, document_id)

    return db.scalars(
        select(DocumentVersion)
        .where(DocumentVersion.document_id == document_id)
        .order_by(DocumentVersion.version.desc())
    ).all()


def get_version(db: Session, company_id: str, document_id: str, version: int):
    get_document(db, company_id, document_id)

    if version < 1:
        raise ValueError("Invalid version number")

    result = db.scalars(
        select(DocumentVersion).where(
            DocumentVersion.document_id == document_id,
            DocumentVersion.version == version,
        )
    ).one_or_none()

    if result is None:
        raise FileNotFoundError("Document version not found")
    return result


def activate_version(db: Session, company_id: str, document_id: str, version: int):
    document = get_document(db, company_id, document_id, lock=True)

    if get_version(db, company_id, document_id, version).status != "indexed":
        raise ValueError("Version is not indexed")
    if document.active_version is not None and version <= document.active_version:
        raise ValueError("Version must be newer")

    document.active_version = version
    document.status = "indexed"
    document.updated_at = utc_now()
    db.flush()
    return document


def update_version_status(
    db: Session, company_id: str, document_id: str, version: int, status: str, **details
):
    if status not in VERSION_STATUSES:
        raise ValueError("Invalid document status")

    document = get_document(db, company_id, document_id)
    document_version = get_version(db, company_id, document_id, version)

    for field in details:
        if field not in VERSION_DETAIL_FIELDS:
            raise ValueError(f"Invalid metadata field: {field}")

    document_version.status = status
    for field, value in details.items():
        setattr(document_version, field, value)

    if document.active_version is None:
        document.status = status

    document.updated_at = utc_now()
    db.flush()
    return document_version


# Users

def get_user_by_email(db: Session, email: str):
    return db.scalars(
        select(User).where(User.email == email.strip().lower())
    ).one_or_none()


def get_user_by_id(db: Session, user_id: str):
    return db.get(User, user_id)


def create_user(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    role: str,
    company_id: str | None = None,
):
    full_name = full_name.strip()
    email = email.strip().lower()

    if not full_name or len(full_name) > 100:
        raise ValueError("Invalid full name")
    if not email or "@" not in email or len(email) > 255:
        raise ValueError("Invalid email address")
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters")
    if len(password) > 128:
        raise ValueError("Password is too long")
    if role not in {"super_admin", "company_admin"}:
        raise ValueError("Invalid user role")

    if role == "super_admin" and company_id is not None:
        raise ValueError("Super Admin cannot belong to a company")
    if role == "company_admin":
        if company_id is None:
            raise ValueError("Company ID is required for Company Admin")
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
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


# WhatsApp and Instagram

def get_channel_account(db: Session, channel: str, account_id: str):
    return db.get(ChannelAccount, (channel, account_id))


def save_channel_account(
    db: Session,
    channel: str,
    account_id: str,
    company_id: str,
    display_name: str,
    access_token: str,
):
    """Link an account to a company, replacing any earlier link and token."""
    get_company(db, company_id)

    account = db.merge(ChannelAccount(
        channel=channel,
        account_id=account_id,
        company_id=company_id,
        display_name=display_name,
        access_token=access_token,
    ))
    db.flush()
    return account


def claim_message(db: Session, channel: str, message_id: str):
    """Return True the first time a message is seen, False for repeats."""
    # Hashed because IDs are case-sensitive and MySQL comparisons are not.
    message_hash = hashlib.sha256(f"{channel}:{message_id}".encode()).hexdigest()
    try:
        with db.begin_nested():
            db.add(ReceivedMessage(message_hash=message_hash))
    except IntegrityError:
        return False
    return True
