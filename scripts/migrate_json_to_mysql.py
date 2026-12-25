"""One-off import of storage/ JSON metadata into MySQL. Safe to run again.

Run: uv run python -m scripts.migrate_json_to_mysql
"""
from sqlalchemy import select

from app.config import STORAGE_DIR
from app.database import SessionLocal
from app.documents import COUNT_FIELDS, TIME_FIELDS, db_time
from app.models import Company, Document, DocumentVersion
from app.storage import read_json


def migrate_company(db, company_path, counts):
    metadata = read_json(company_path / "metadata.json")
    company_id = metadata["company_id"]

    if company_id != company_path.name:
        raise ValueError("Company ID mismatch")

    if db.get(Company, company_id) is None:
        db.add(Company(
            company_id=company_id,
            company_name=metadata["company_name"],
            status=metadata["status"],
            created_at=db_time(metadata["created_at"]),
        ))
        db.flush()
        counts["companies"] += 1

    for document_path in sorted((company_path / "documents").glob("doc_*")):
        migrate_document(db, company_id, document_path, counts)


def migrate_document(db, company_id, document_path, counts):
    active = read_json(document_path / "metadata.json")
    document_id = active["document_id"]

    if document_id != document_path.name or active["company_id"] != company_id:
        raise ValueError("Document ownership mismatch")

    records = [read_json(path) for path in document_path.glob("v*_metadata.json")]
    versions = {record["version"]: record for record in [*records, active]}

    for record in versions.values():
        if record["company_id"] != company_id or record["document_id"] != document_id:
            raise ValueError("Version ownership mismatch")

    document = db.get(Document, document_id)
    if document is None:
        indexed = active["status"] == "indexed"
        db.add(Document(
            document_id=document_id,
            company_id=company_id,
            active_version=active["version"] if indexed else None,
            status=active["status"],
            created_at=db_time(versions[min(versions)]["uploaded_at"]),
            updated_at=db_time(active.get("indexed_at") or active["uploaded_at"]),
        ))
        db.flush()
        counts["documents"] += 1
    elif document.company_id != company_id:
        raise ValueError("Database ownership mismatch")

    for number, record in sorted(versions.items()):
        exists = db.scalar(select(DocumentVersion).where(
            DocumentVersion.document_id == document_id,
            DocumentVersion.version == number,
        ))
        if exists is not None:
            continue

        db.add(DocumentVersion(
            document_id=document_id,
            version=number,
            original_name=record["original_name"],
            stored_name=record["stored_name"],
            file_type=record["file_type"],
            status=record["status"],
            uploaded_at=db_time(record["uploaded_at"]),
            **{field: record.get(field) for field in COUNT_FIELDS},
            **{field: db_time(record.get(field)) for field in TIME_FIELDS},
        ))
        db.flush()
        counts["versions"] += 1


def main():
    if not STORAGE_DIR.is_dir():
        raise FileNotFoundError("Storage folder not found")

    counts = {"companies": 0, "documents": 0, "versions": 0}

    # begin() rolls everything back if any company fails.
    with SessionLocal.begin() as db:
        for company_path in sorted(STORAGE_DIR.glob("company_*")):
            migrate_company(db, company_path, counts)

    print("Migration completed:", counts)


if __name__ == "__main__":
    main()
