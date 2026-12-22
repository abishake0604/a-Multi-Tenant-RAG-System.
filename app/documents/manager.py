
import os
import json
import shutil
import re

from pathlib import Path
from datetime import datetime, timezone

from app.documents.loader import load_document
from app.rag.chunking import chunk_text
from app.rag.embeddings import generate_embeddings

from app.rag.vector_store import (
    store_embeddings,
    delete_document_version
)

from app.database.connection import SessionLocal

from app.database.document_repository import (
    create_document as db_create_document,
    get_document as db_get_document,
    list_documents as db_list_documents
)

from app.database.version_repository import (
    create_version as db_create_version,
    update_version_status,
    activate_version,
    get_version as db_get_version,
    list_versions as db_list_versions
)


BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage"

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv",
    ".xlsx"
}


def sync_document_status(metadata):

    details = {}

    for field in (
        "character_count",
        "chunk_count",
        "embedding_count",
        "failed_stage"
    ):

        if field in metadata:
            details[field] = metadata[field]

    for field in (
        "processed_at",
        "indexed_at",
        "failed_at",
        "recovered_at"
    ):

        if field in metadata:

            if metadata[field] is None:
                details[field] = None
                continue

            value = datetime.fromisoformat(
                metadata[field]
            )

            if value.tzinfo is not None:

                value = value.astimezone(
                    timezone.utc
                ).replace(tzinfo=None)

            details[field] = value

    if metadata["status"] == "indexed":

        details["failed_stage"] = None
        details["failed_at"] = None

    with SessionLocal() as db:

        try:

            update_version_status(
                db,
                metadata["company_id"],
                metadata["document_id"],
                metadata["version"],
                metadata["status"],
                **details
            )

            if metadata["status"] == "indexed":

                document = db_get_document(
                    db,
                    metadata["company_id"],
                    metadata["document_id"]
                )

                if (
                    document.active_version is None
                    or metadata["version"] > document.active_version
                ):

                    activate_version(
                        db,
                        metadata["company_id"],
                        metadata["document_id"],
                        metadata["version"]
                    )

            db.commit()

        except Exception:

            db.rollback()

            raise


def upload_document(company_id, file_path):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    company_path = STORAGE_DIR / company_id

    if not (company_path / "metadata.json").is_file():
        raise ValueError("Company does not exist")

    source_file = Path(file_path).expanduser()

    if not source_file.is_file():
        raise FileNotFoundError("Document not found")

    extension = source_file.suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported document format")

    document_folder = None
    folder_created = False

    with SessionLocal() as db:

        try:

            document = db_create_document(
                db, company_id
            )

            document_id = document.document_id

            version = db_create_version(
                db,
                company_id,
                document_id,
                source_file.name,
                extension
            )

            document_folder = (
                company_path / "documents" / document_id
            )

            document_folder.mkdir(
                parents=True,
                exist_ok=False
            )

            folder_created = True

            destination = (
                document_folder / version.stored_name
            )

            shutil.copy2(source_file, destination)

            document_data = {
                "document_id": document_id,
                "company_id": company_id,
                "original_name": version.original_name,
                "stored_name": version.stored_name,
                "file_type": version.file_type,
                "version": version.version,
                "status": version.status,
                "uploaded_at": version.uploaded_at.replace(
                    tzinfo=timezone.utc
                ).isoformat()
            }

            metadata_path = (
                document_folder / "metadata.json"
            )

            with open(
                metadata_path, "w", encoding="utf-8"
            ) as file:

                json.dump(
                    document_data,
                    file,
                    indent=4
                )

        except Exception:

            db.rollback()

            if folder_created:
                shutil.rmtree(document_folder)

            raise

        db.commit()

        return document_data


def process_document(company_id, document_id):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    company_path = STORAGE_DIR / company_id

    document_folder = (
        company_path / "documents" / document_id
    )

    metadata_path = document_folder / "metadata.json"

    if not metadata_path.is_file():
        raise FileNotFoundError("Document not found")

    with open(
        metadata_path, "r", encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    if metadata["company_id"] != company_id:
        raise ValueError("Company mismatch")

    if metadata["document_id"] != document_id:
        raise ValueError("Document mismatch")

    source_file = document_folder / metadata["stored_name"]

    processed_folder = (
        company_path / "processed" / document_id
    )

    processed_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    version = metadata["version"]

    output_path = processed_folder / f"v{version}.txt"

    try:

        text = load_document(source_file)

        output_path.write_text(
            text,
            encoding="utf-8"
        )

        metadata["status"] = "extracted"

        metadata["processed_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        metadata["character_count"] = len(text)

    except Exception:

        metadata["status"] = "failed"

        with open(
            metadata_path, "w", encoding="utf-8"
        ) as file:

            json.dump(metadata, file, indent=4)

        raise

    with open(
        metadata_path, "w", encoding="utf-8"
    ) as file:

        json.dump(metadata, file, indent=4)

    sync_document_status(metadata)

    return {
        "document_id": document_id,
        "company_id": company_id,
        "version": version,
        "status": "extracted",
        "character_count": len(text),
        "processed_path": str(output_path)
    }


def chunk_document(company_id, document_id):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    company_path = STORAGE_DIR / company_id

    document_folder = (
        company_path / "documents" / document_id
    )

    metadata_path = document_folder / "metadata.json"

    with open(
        metadata_path, "r", encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    if metadata["company_id"] != company_id:
        raise ValueError("Company mismatch")

    if metadata["document_id"] != document_id:
        raise ValueError("Document mismatch")

    version = metadata["version"]

    processed_folder = (
        company_path / "processed" / document_id
    )

    text_path = processed_folder / f"v{version}.txt"

    if not text_path.is_file():
        raise FileNotFoundError(
            "Extract the document first"
        )

    text = text_path.read_text(encoding="utf-8")

    chunks = chunk_text(text)

    if not chunks:
        raise ValueError("No text chunks generated")

    chunk_data = []

    for index, chunk in enumerate(chunks):

        chunk_data.append({
            "chunk_id": f"{document_id}_v{version}_{index}",
            "company_id": company_id,
            "document_id": document_id,
            "version": version,
            "text": chunk
        })

    output_path = (
        processed_folder / f"v{version}_chunks.json"
    )

    with open(
        output_path, "w", encoding="utf-8"
    ) as file:

        json.dump(
            chunk_data,
            file,
            indent=4,
            ensure_ascii=False
        )

    metadata["status"] = "chunked"
    metadata["chunk_count"] = len(chunks)

    with open(
        metadata_path, "w", encoding="utf-8"
    ) as file:

        json.dump(metadata, file, indent=4)

    sync_document_status(metadata)

    return chunk_data


def index_document(company_id, document_id):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    company_path = STORAGE_DIR / company_id

    document_folder = (
        company_path / "documents" / document_id
    )

    metadata_path = document_folder / "metadata.json"

    if not metadata_path.is_file():
        raise FileNotFoundError("Document not found")

    with open(
        metadata_path, "r", encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    if metadata["company_id"] != company_id:
        raise ValueError("Company mismatch")

    if metadata["document_id"] != document_id:
        raise ValueError("Document mismatch")

    version = metadata["version"]

    processed_folder = (
        company_path / "processed" / document_id
    )

    chunks_path = (
        processed_folder / f"v{version}_chunks.json"
    )

    if not chunks_path.is_file():
        raise FileNotFoundError(
            "Chunk the document first"
        )

    with open(
        chunks_path, "r", encoding="utf-8"
    ) as file:

        chunks = json.load(file)

    if not chunks:
        raise ValueError("No chunks available")

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(texts)

    total_vectors = store_embeddings(
        company_id,
        chunks,
        embeddings
    )

    metadata["status"] = "indexed"

    metadata["indexed_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    metadata["embedding_count"] = len(embeddings)

    with open(
        metadata_path, "w", encoding="utf-8"
    ) as file:

        json.dump(metadata, file, indent=4)

    sync_document_status(metadata)

    return {
        "company_id": company_id,
        "document_id": document_id,
        "status": "indexed",
        "embedding_count": len(embeddings),
        "embedding_dimensions": len(embeddings[0]),
        "total_company_vectors": total_vectors
    }


def create_document_version(
    company_id, document_id, file_path
):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    document_folder = (
        STORAGE_DIR / company_id
        / "documents" / document_id
    )

    metadata_path = document_folder / "metadata.json"

    if not metadata_path.is_file():
        raise FileNotFoundError("Document not found")

    with open(
        metadata_path, "r", encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    if metadata["company_id"] != company_id:
        raise ValueError("Company mismatch")

    if metadata["document_id"] != document_id:
        raise ValueError("Document mismatch")

    if metadata["status"] != "indexed":
        raise ValueError("Current document is not indexed")

    source_path = Path(file_path).expanduser()

    if not source_path.is_file():
        raise FileNotFoundError("Updated file not found")

    extension = source_path.suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    created_files = []

    with SessionLocal() as db:

        try:

            version = db_create_version(
                db,
                company_id,
                document_id,
                source_path.name,
                extension
            )

            new_version = version.version

            destination = (
                document_folder / version.stored_name
            )

            version_metadata_path = (
                document_folder /
                f"v{new_version}_metadata.json"
            )

            if (
                list(document_folder.glob(f"v{new_version}.*"))
                or version_metadata_path.exists()
            ):

                raise ValueError(
                    "Version already exists in storage"
                )

            created_files.append(destination)

            shutil.copy2(source_path, destination)

            version_metadata = {
                "company_id": company_id,
                "document_id": document_id,
                "original_name": version.original_name,
                "stored_name": version.stored_name,
                "file_type": version.file_type,
                "version": new_version,
                "status": version.status,
                "uploaded_at": version.uploaded_at.replace(
                    tzinfo=timezone.utc
                ).isoformat()
            }

            created_files.append(version_metadata_path)

            with open(
                version_metadata_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    version_metadata,
                    file,
                    indent=4
                )

        except Exception:

            db.rollback()

            for path in created_files:
                path.unlink(missing_ok=True)

            raise

        db.commit()

        return version_metadata


def process_document_version(
    company_id, document_id, version
):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    if type(version) is not int or version < 2:
        raise ValueError("Invalid version")

    company_path = STORAGE_DIR / company_id

    document_folder = (
        company_path / "documents" / document_id
    )

    metadata_path = document_folder / "metadata.json"

    version_metadata_path = (
        document_folder / f"v{version}_metadata.json"
    )

    if not metadata_path.is_file():
        raise FileNotFoundError("Document not found")

    if not version_metadata_path.is_file():
        raise FileNotFoundError("Version not found")

    with open(
        metadata_path, "r", encoding="utf-8"
    ) as file:

        active_metadata = json.load(file)

    with open(
        version_metadata_path, "r", encoding="utf-8"
    ) as file:

        new_metadata = json.load(file)

    for metadata in (active_metadata, new_metadata):

        if metadata["company_id"] != company_id:
            raise ValueError("Company mismatch")

        if metadata["document_id"] != document_id:
            raise ValueError("Document mismatch")

    old_version = active_metadata["version"]

    if active_metadata["status"] != "indexed":
        raise ValueError("Active document is not indexed")

    if version <= old_version:
        raise ValueError("Version must be newer")

    if new_metadata["version"] != version:
        raise ValueError("Version mismatch")

    # Step 1: Extract text

    source_file = (
        document_folder / new_metadata["stored_name"]
    )

    text = load_document(source_file)

    processed_folder = (
        company_path / "processed" / document_id
    )

    processed_folder.mkdir(
        parents=True,
        exist_ok=True
    )

    text_path = processed_folder / f"v{version}.txt"

    text_path.write_text(text, encoding="utf-8")

    new_metadata["processed_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    # Step 2: Generate chunks

    text_chunks = chunk_text(text)

    if not text_chunks:
        raise ValueError("No chunks generated")

    chunks = []

    for index, chunk in enumerate(text_chunks):

        chunks.append({
            "chunk_id": (
                f"{document_id}_v{version}_{index}"
            ),
            "company_id": company_id,
            "document_id": document_id,
            "version": version,
            "text": chunk
        })

    chunks_path = (
        processed_folder / f"v{version}_chunks.json"
    )

    with open(
        chunks_path, "w", encoding="utf-8"
    ) as file:

        json.dump(chunks, file, indent=4)

    # Step 3: Generate embeddings

    embeddings = generate_embeddings(
        [chunk["text"] for chunk in chunks]
    )

    # Step 4: Store new vectors

    delete_document_version(
        company_id, document_id, version
    )

    store_embeddings(
        company_id, chunks, embeddings
    )

    # Step 5: Prepare new metadata

    if new_metadata["status"] == "failed":

        new_metadata.pop("failed_at", None)
        new_metadata.pop("failed_stage", None)

        new_metadata["recovered_at"] = datetime.now(
            timezone.utc
        ).isoformat()

    new_metadata["status"] = "indexed"

    new_metadata["character_count"] = len(text)

    new_metadata["chunk_count"] = len(chunks)

    new_metadata["embedding_count"] = len(embeddings)

    new_metadata["indexed_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    # Preserve previous version metadata

    old_metadata_path = (
        document_folder /
        f"v{old_version}_metadata.json"
    )

    with open(
        old_metadata_path, "w", encoding="utf-8"
    ) as file:

        json.dump(active_metadata, file, indent=4)

    with open(
        version_metadata_path, "w", encoding="utf-8"
    ) as file:

        json.dump(new_metadata, file, indent=4)

    # Step 6: Activate the new version

    temporary_path = (
        document_folder / "metadata.tmp"
    )

    with open(
        temporary_path, "w", encoding="utf-8"
    ) as file:

        json.dump(new_metadata, file, indent=4)

    os.replace(temporary_path, metadata_path)

    # Synchronize active version with MySQL

    sync_document_status(new_metadata)

    # Step 7: Remove outdated vectors

    cleanup_status = "completed"

    try:

        delete_document_version(
            company_id, document_id, old_version
        )

    except Exception as error:

        cleanup_status = f"Cleanup pending: {error}"

    return {
        "company_id": company_id,
        "document_id": document_id,
        "previous_version": old_version,
        "active_version": version,
        "status": "indexed",
        "chunk_count": len(chunks),
        "embedding_count": len(embeddings),
        "cleanup_status": cleanup_status
    }


def update_document(company_id, document_id, file_path):

    new_version = create_document_version(
        company_id, document_id, file_path
    )

    version = new_version["version"]

    document_folder = (
        STORAGE_DIR / company_id / "documents"
        / document_id
    )

    metadata_path = document_folder / "metadata.json"

    version_metadata_path = (
        document_folder / f"v{version}_metadata.json"
    )

    try:

        result = process_document_version(
            company_id, document_id, version
        )

        return result

    except Exception:

        with open(
            metadata_path, "r", encoding="utf-8"
        ) as file:

            active_metadata = json.load(file)

        if active_metadata["version"] == version:

            raise

        with open(
            version_metadata_path, "r", encoding="utf-8"
        ) as file:

            version_metadata = json.load(file)

        version_metadata["status"] = "failed"

        version_metadata["failed_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        temporary_path = version_metadata_path.with_suffix(
            ".tmp"
        )

        with open(
            temporary_path, "w", encoding="utf-8"
        ) as file:

            json.dump(version_metadata, file, indent=4)

        os.replace(
            temporary_path, version_metadata_path
        )

        sync_document_status(version_metadata)

        raise


def upload_and_process_document(company_id, file_path):

    uploaded_document = upload_document(
        company_id, file_path
    )

    document_id = uploaded_document["document_id"]

    metadata_path = (
        STORAGE_DIR / company_id / "documents"
        / document_id / "metadata.json"
    )

    stage = "extraction"

    try:

        process_document(company_id, document_id)

        stage = "chunking"

        chunk_document(company_id, document_id)

        stage = "indexing"

        result = index_document(company_id, document_id)

        return result

    except Exception:

        with open(
            metadata_path, "r", encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        metadata["status"] = "failed"

        metadata["failed_stage"] = stage

        metadata["failed_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        temporary_path = metadata_path.with_suffix(".tmp")

        with open(
            temporary_path, "w", encoding="utf-8"
        ) as file:

            json.dump(metadata, file, indent=4)

        os.replace(temporary_path, metadata_path)

        sync_document_status(metadata)

        raise


def retry_failed_document(company_id, document_id):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    metadata_path = (
        STORAGE_DIR / company_id / "documents"
        / document_id / "metadata.json"
    )

    if not metadata_path.is_file():
        raise FileNotFoundError("Document not found")

    with open(
        metadata_path, "r", encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    if metadata["company_id"] != company_id:
        raise ValueError("Company mismatch")

    if metadata["document_id"] != document_id:
        raise ValueError("Document mismatch")

    if metadata["status"] != "failed":
        raise ValueError("Only failed documents can be retried")

    stage = metadata.get("failed_stage")

    if stage not in {
        "extraction",
        "chunking",
        "indexing"
    }:
        raise ValueError("Invalid failed stage")

    try:

        if stage == "extraction":

            process_document(company_id, document_id)

            stage = "chunking"

        if stage == "chunking":

            chunk_document(company_id, document_id)

            stage = "indexing"

        if stage == "indexing":

            delete_document_version(
                company_id,
                document_id,
                metadata["version"]
            )

            result = index_document(
                company_id, document_id
            )

        with open(
            metadata_path, "r", encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        metadata.pop("failed_stage", None)

        metadata.pop("failed_at", None)

        metadata["recovered_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        temporary_path = metadata_path.with_suffix(".tmp")

        with open(
            temporary_path, "w", encoding="utf-8"
        ) as file:

            json.dump(metadata, file, indent=4)

        os.replace(temporary_path, metadata_path)

        sync_document_status(metadata)

        return result

    except Exception:

        with open(
            metadata_path, "r", encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        metadata["status"] = "failed"

        metadata["failed_stage"] = stage

        metadata["failed_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        temporary_path = metadata_path.with_suffix(".tmp")

        with open(
            temporary_path, "w", encoding="utf-8"
        ) as file:

            json.dump(metadata, file, indent=4)

        os.replace(temporary_path, metadata_path)

        sync_document_status(metadata)

        raise


def retry_failed_version(
    company_id, document_id, version
):

    if not re.fullmatch(
        r"company_[a-f0-9]{32}", company_id
    ):
        raise ValueError("Invalid company ID")

    if not re.fullmatch(
        r"doc_[a-f0-9]{32}", document_id
    ):
        raise ValueError("Invalid document ID")

    if type(version) is not int or version < 2:
        raise ValueError("Invalid version")

    document_folder = (
        STORAGE_DIR / company_id / "documents"
        / document_id
    )

    metadata_path = document_folder / "metadata.json"

    version_metadata_path = (
        document_folder / f"v{version}_metadata.json"
    )

    if not metadata_path.is_file():
        raise FileNotFoundError("Document not found")

    if not version_metadata_path.is_file():
        raise FileNotFoundError("Version not found")

    with open(
        metadata_path, "r", encoding="utf-8"
    ) as file:

        active_metadata = json.load(file)

    with open(
        version_metadata_path, "r", encoding="utf-8"
    ) as file:

        version_metadata = json.load(file)

    for metadata in (active_metadata, version_metadata):

        if metadata["company_id"] != company_id:
            raise ValueError("Company mismatch")

        if metadata["document_id"] != document_id:
            raise ValueError("Document mismatch")

    if version_metadata["version"] != version:
        raise ValueError("Version mismatch")

    if version_metadata["status"] != "failed":
        raise ValueError("Only failed versions can be retried")

    if active_metadata["status"] != "indexed":
        raise ValueError("Active document is not indexed")

    if version <= active_metadata["version"]:
        raise ValueError("Version must be newer")

    try:

        result = process_document_version(
            company_id, document_id, version
        )

        return result

    except Exception:

        with open(
            metadata_path, "r", encoding="utf-8"
        ) as file:

            active_metadata = json.load(file)

        if active_metadata["version"] == version:

            raise

        with open(
            version_metadata_path, "r", encoding="utf-8"
        ) as file:

            version_metadata = json.load(file)

        version_metadata["status"] = "failed"

        version_metadata["failed_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        temporary_path = version_metadata_path.with_suffix(
            ".tmp"
        )

        with open(
            temporary_path, "w", encoding="utf-8"
        ) as file:

            json.dump(version_metadata, file, indent=4)

        os.replace(
            temporary_path, version_metadata_path
        )

        sync_document_status(version_metadata)

        raise


# MySQL document formatting

def format_document(db, document):

    if document.active_version is not None:

        version = db_get_version(
            db,
            document.company_id,
            document.document_id,
            document.active_version
        )

    else:

        versions = db_list_versions(
            db,
            document.company_id,
            document.document_id
        )

        version = versions[0] if versions else None

    result = {
        "company_id": document.company_id,
        "document_id": document.document_id,
        "active_version": document.active_version,
        "status": document.status,
        "created_at": document.created_at.replace(
            tzinfo=timezone.utc
        ).isoformat(),
        "updated_at": document.updated_at.replace(
            tzinfo=timezone.utc
        ).isoformat()
    }

    if version is not None:

        result.update({
            "version": version.version,
            "original_name": version.original_name,
            "stored_name": version.stored_name,
            "file_type": version.file_type,
            "status": version.status
        })

        for field in (
            "character_count",
            "chunk_count",
            "embedding_count",
            "failed_stage"
        ):

            value = getattr(version, field)

            if value is not None:

                result[field] = value

        for field in (
            "uploaded_at",
            "processed_at",
            "indexed_at",
            "failed_at",
            "recovered_at"
        ):

            value = getattr(version, field)

            if value is not None:

                result[field] = value.replace(
                    tzinfo=timezone.utc
                ).isoformat()

    return result


# Retrieve all company documents from MySQL

def list_documents(company_id):

    with SessionLocal() as db:

        documents = db_list_documents(
            db, company_id
        )

        return [
            format_document(db, document)
            for document in documents
        ]


# Retrieve a specific company document from MySQL

def get_document(company_id, document_id):

    with SessionLocal() as db:

        document = db_get_document(
            db,
            company_id,
            document_id
        )

        return format_document(db, document)
