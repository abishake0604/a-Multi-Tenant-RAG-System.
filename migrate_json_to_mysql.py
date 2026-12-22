import json

from pathlib import Path
from datetime import datetime, timezone

from sqlalchemy import select

from app.database.connection import SessionLocal

from app.database.models import (
    Company,
    Document,
    DocumentVersion
)


BASE_DIR = Path(__file__).resolve().parent

STORAGE_DIR = BASE_DIR / "storage"


def read_json(file_path):

    with open(file_path, "r", encoding="utf-8") as file:

        return json.load(file)


def parse_datetime(value):

    if not value:
        return None

    result = datetime.fromisoformat(value)

    if result.tzinfo is not None:

        result = result.astimezone(timezone.utc)

    return result.replace(tzinfo=None)


def migrate_data():

    if not STORAGE_DIR.is_dir():

        raise FileNotFoundError("Storage folder not found")

    company_count = 0
    document_count = 0
    version_count = 0

    with SessionLocal() as db:

        try:

            for company_path in sorted(
                STORAGE_DIR.glob("company_*")
            ):

                company_metadata_path = (
                    company_path / "metadata.json"
                )

                if not company_metadata_path.is_file():

                    raise FileNotFoundError(
                        company_metadata_path
                    )

                metadata = read_json(
                    company_metadata_path
                )

                company_id = metadata["company_id"]

                if company_id != company_path.name:

                    raise ValueError("Company ID mismatch")

                company = db.get(Company, company_id)

                if company is None:

                    company = Company(
                        company_id=company_id,
                        company_name=metadata["company_name"],
                        status=metadata["status"],
                        created_at=parse_datetime(
                            metadata["created_at"]
                        )
                    )

                    db.add(company)
                    db.flush()

                    company_count += 1

                documents_path = company_path / "documents"

                for document_path in sorted(
                    documents_path.glob("doc_*")
                ):

                    active_metadata = read_json(
                        document_path / "metadata.json"
                    )

                    document_id = active_metadata["document_id"]

                    if (
                        document_id != document_path.name
                        or active_metadata["company_id"] != company_id
                    ):

                        raise ValueError("Document ownership mismatch")

                    version_records = {}

                    for version_file in document_path.glob(
                        "v*_metadata.json"
                    ):

                        version_metadata = read_json(
                            version_file
                        )

                        version_records[
                            version_metadata["version"]
                        ] = version_metadata

                    version_records[
                        active_metadata["version"]
                    ] = active_metadata

                    for record in version_records.values():

                        if (
                            record["company_id"] != company_id
                            or record["document_id"] != document_id
                        ):

                            raise ValueError("Version ownership mismatch")

                    first_version = version_records[
                        min(version_records)
                    ]

                    document = db.get(
                        Document, document_id
                    )

                    if document is None:

                        document = Document(
                            document_id=document_id,
                            company_id=company_id,
                            active_version=(
                                active_metadata["version"]
                                if active_metadata["status"] == "indexed"
                                else None
                            ),
                            status=active_metadata["status"],
                            created_at=parse_datetime(
                                first_version["uploaded_at"]
                            ),
                            updated_at=parse_datetime(
                                active_metadata.get("indexed_at")
                                or active_metadata["uploaded_at"]
                            )
                        )

                        db.add(document)
                        db.flush()

                        document_count += 1

                    elif document.company_id != company_id:

                        raise ValueError("Database ownership mismatch")

                    for version_number, record in sorted(
                        version_records.items()
                    ):

                        existing_version = db.scalar(
                            select(DocumentVersion).where(
                                DocumentVersion.document_id == document_id,
                                DocumentVersion.version == version_number
                            )
                        )

                        if existing_version is not None:
                            continue

                        version = DocumentVersion(
                            document_id=document_id,
                            version=version_number,
                            original_name=record["original_name"],
                            stored_name=record["stored_name"],
                            file_type=record["file_type"],
                            status=record["status"],
                            character_count=record.get(
                                "character_count"
                            ),
                            chunk_count=record.get(
                                "chunk_count"
                            ),
                            embedding_count=record.get(
                                "embedding_count"
                            ),
                            failed_stage=record.get(
                                "failed_stage"
                            ),
                            uploaded_at=parse_datetime(
                                record["uploaded_at"]
                            ),
                            processed_at=parse_datetime(
                                record.get("processed_at")
                            ),
                            indexed_at=parse_datetime(
                                record.get("indexed_at")
                            ),
                            failed_at=parse_datetime(
                                record.get("failed_at")
                            ),
                            recovered_at=parse_datetime(
                                record.get("recovered_at")
                            )
                        )

                        db.add(version)
                        db.flush()

                        version_count += 1

            db.commit()

            print("\nMigration completed successfully!")
            print("Companies migrated:", company_count)
            print("Documents migrated:", document_count)
            print("Versions migrated:", version_count)

        except Exception:

            db.rollback()

            print("Migration failed. Database changes rolled back.")

            raise


if __name__ == "__main__":

    migrate_data()