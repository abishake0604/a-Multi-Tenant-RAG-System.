from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database.models import Document, DocumentVersion

from app.database.document_repository import get_document


def create_version(
    db: Session,
    company_id: str,
    document_id: str,
    original_name: str,
    file_type: str
):

    get_document(db, company_id, document_id)

    statement = (
        select(Document)
        .where(
            Document.company_id == company_id,
            Document.document_id == document_id
        )
        .with_for_update()
    )

    db.scalars(statement).one()

    latest_version = db.scalar(
        select(func.max(DocumentVersion.version))
        .where(
            DocumentVersion.document_id == document_id
        )
    )

    new_version = (latest_version or 0) + 1

    version = DocumentVersion(
        document_id=document_id,
        version=new_version,
        original_name=original_name,
        stored_name=f"v{new_version}{file_type}",
        file_type=file_type,
        status="pending_processing"
    )

    db.add(version)
    db.flush()

    return version


def list_versions(
    db: Session,
    company_id: str,
    document_id: str
):

    get_document(db, company_id, document_id)

    statement = (
        select(DocumentVersion)
        .where(
            DocumentVersion.document_id == document_id
        )
        .order_by(DocumentVersion.version.desc())
    )

    return db.scalars(statement).all()


def get_version(
    db: Session,
    company_id: str,
    document_id: str,
    version: int
):

    get_document(db, company_id, document_id)

    if version < 1:
        raise ValueError("Invalid version number")

    statement = select(DocumentVersion).where(
        DocumentVersion.document_id == document_id,
        DocumentVersion.version == version
    )

    result = db.scalars(statement).one_or_none()

    if result is None:
        raise FileNotFoundError("Document version not found")

    return result


def activate_version(
    db: Session,
    company_id: str,
    document_id: str,
    version: int
):

    get_document(db, company_id, document_id)

    statement = (
        select(Document)
        .where(
            Document.company_id == company_id,
            Document.document_id == document_id
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    document = db.scalars(statement).one()

    document_version = get_version(
        db, company_id, document_id, version
    )

    if document_version.status != "indexed":
        raise ValueError("Version is not indexed")

    if (
        document.active_version is not None
        and version <= document.active_version
    ):
        raise ValueError("Version must be newer")

    document.active_version = version
    document.status = "indexed"

    document.updated_at = (
        datetime.now(timezone.utc).replace(tzinfo=None)
    )

    db.flush()

    return document


def update_version_status(
    db: Session,
    company_id: str,
    document_id: str,
    version: int,
    status: str,
    **details
):

    allowed_statuses = {
        "pending_processing",
        "extracted",
        "chunked",
        "indexed",
        "failed"
    }

    if status not in allowed_statuses:
        raise ValueError("Invalid document status")

    document = get_document(
        db, company_id, document_id
    )

    document_version = get_version(
        db, company_id, document_id, version
    )

    allowed_fields = {
        "character_count",
        "chunk_count",
        "embedding_count",
        "processed_at",
        "indexed_at",
        "failed_stage",
        "failed_at",
        "recovered_at"
    }

    for field in details:

        if field not in allowed_fields:
            raise ValueError(
                f"Invalid metadata field: {field}"
            )

    document_version.status = status

    for field, value in details.items():

        setattr(document_version, field, value)

    if document.active_version is None:

        document.status = status

    document.updated_at = datetime.now(
        timezone.utc
    ).replace(tzinfo=None)

    db.flush()

    return document_version