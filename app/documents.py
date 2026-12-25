"""Document lifecycle: upload, extract, chunk, index, update and retry.

Files and their JSON metadata live in storage/. MySQL mirrors the status and
decides which version is active.
"""
import shutil
from datetime import datetime, timezone
from pathlib import Path

from app import repository
from app.database import SessionLocal
from app.extraction import LOADERS, chunk_text, load_document
from app.rag import delete_document_version, generate_embeddings, store_embeddings
from app.storage import (
    company_dir,
    document_dir,
    now_iso,
    processed_dir,
    read_json,
    write_json,
)

ALLOWED_EXTENSIONS = set(LOADERS)

COUNT_FIELDS = ("character_count", "chunk_count", "embedding_count", "failed_stage")
TIME_FIELDS = ("processed_at", "indexed_at", "failed_at", "recovered_at")


# Metadata

def utc_iso(value):
    """Format a naive UTC datetime from the database."""
    return value.replace(tzinfo=timezone.utc).isoformat()


def db_time(value):
    """Convert an ISO string from metadata to the naive UTC used in the database."""
    if value is None:
        return None
    value = datetime.fromisoformat(value)
    if value.tzinfo is not None:
        value = value.astimezone(timezone.utc).replace(tzinfo=None)
    return value


def new_metadata(company_id, document_id, version):
    return {
        "company_id": company_id,
        "document_id": document_id,
        "original_name": version.original_name,
        "stored_name": version.stored_name,
        "file_type": version.file_type,
        "version": version.version,
        "status": version.status,
        "uploaded_at": utc_iso(version.uploaded_at),
    }


def active_path(company_id, document_id):
    return document_dir(company_id, document_id) / "metadata.json"


def version_path(company_id, document_id, version):
    return document_dir(company_id, document_id) / f"v{version}_metadata.json"


def load_metadata(path, company_id, document_id, missing="Document not found"):
    if not path.is_file():
        raise FileNotFoundError(missing)

    metadata = read_json(path)
    if metadata["company_id"] != company_id:
        raise ValueError("Company mismatch")
    if metadata["document_id"] != document_id:
        raise ValueError("Document mismatch")
    return metadata


def sync_document_status(metadata):
    """Copy a version's metadata to MySQL, activating it once it is indexed."""
    details = {field: metadata[field] for field in COUNT_FIELDS if field in metadata}
    details |= {
        field: db_time(metadata[field]) for field in TIME_FIELDS if field in metadata
    }

    indexed = metadata["status"] == "indexed"
    if indexed:
        details |= {"failed_stage": None, "failed_at": None}

    key = (metadata["company_id"], metadata["document_id"])
    version = metadata["version"]

    # begin() commits on success and rolls back on any error.
    with SessionLocal.begin() as db:
        repository.update_version_status(
            db, *key, version, metadata["status"], **details
        )
        if indexed:
            active = repository.get_document(db, *key).active_version
            if active is None or version > active:
                repository.activate_version(db, *key, version)


def save_metadata(path, metadata):
    write_json(path, metadata)
    sync_document_status(metadata)


def mark_failed(path, **details):
    metadata = read_json(path)
    metadata.update(status="failed", failed_at=now_iso(), **details)
    save_metadata(path, metadata)


def mark_recovered(metadata):
    metadata.pop("failed_stage", None)
    metadata.pop("failed_at", None)
    metadata["recovered_at"] = now_iso()


# Processing stages: each reads the previous stage's output from disk and
# updates the metadata in memory. The caller decides when to save it.

def processed_file(metadata, suffix):
    folder = processed_dir(metadata["company_id"], metadata["document_id"])
    return folder / f"v{metadata['version']}{suffix}"


def extract_stage(metadata):
    folder = document_dir(metadata["company_id"], metadata["document_id"])
    text = load_document(folder / metadata["stored_name"])

    text_path = processed_file(metadata, ".txt")
    text_path.parent.mkdir(parents=True, exist_ok=True)
    text_path.write_text(text, encoding="utf-8")

    metadata.update(
        status="extracted", processed_at=now_iso(), character_count=len(text)
    )


def chunk_stage(metadata):
    text_path = processed_file(metadata, ".txt")
    if not text_path.is_file():
        raise FileNotFoundError("Extract the document first")

    chunks = chunk_text(text_path.read_text(encoding="utf-8"))
    if not chunks:
        raise ValueError("No text chunks generated")

    document_id, version = metadata["document_id"], metadata["version"]
    write_json(processed_file(metadata, "_chunks.json"), [
        {
            "chunk_id": f"{document_id}_v{version}_{index}",
            "company_id": metadata["company_id"],
            "document_id": document_id,
            "version": version,
            "text": chunk,
        }
        for index, chunk in enumerate(chunks)
    ])

    metadata.update(status="chunked", chunk_count=len(chunks))


def index_stage(metadata):
    chunks_path = processed_file(metadata, "_chunks.json")
    if not chunks_path.is_file():
        raise FileNotFoundError("Chunk the document first")

    chunks = read_json(chunks_path)
    if not chunks:
        raise ValueError("No chunks available")

    company_id, document_id = metadata["company_id"], metadata["document_id"]
    embeddings = generate_embeddings([chunk["text"] for chunk in chunks])

    # Clear anything left behind by an earlier failed attempt.
    delete_document_version(company_id, document_id, metadata["version"])
    total_vectors = store_embeddings(company_id, chunks, embeddings)

    metadata.update(
        status="indexed", indexed_at=now_iso(), embedding_count=len(embeddings)
    )
    return {
        "company_id": company_id,
        "document_id": document_id,
        "status": "indexed",
        "embedding_count": len(embeddings),
        "embedding_dimensions": len(embeddings[0]),
        "total_company_vectors": total_vectors,
    }


STAGES = {
    "extraction": extract_stage,
    "chunking": chunk_stage,
    "indexing": index_stage,
}


# First version of a document: progress is saved after every stage, so a
# failed document can be resumed from the stage that failed.

def run_stages(path, start="extraction", recovering=False):
    names = list(STAGES)
    stage = start

    try:
        metadata = read_json(path)
        for stage in names[names.index(start):]:
            result = STAGES[stage](metadata)
            save_metadata(path, metadata)

        if recovering:
            mark_recovered(metadata)
            save_metadata(path, metadata)
        return result
    except Exception:
        mark_failed(path, failed_stage=stage)
        raise


def upload_document(company_id, file_path):
    company_path = company_dir(company_id)
    if not (company_path / "metadata.json").is_file():
        raise ValueError("Company does not exist")

    source = Path(file_path).expanduser()
    if not source.is_file():
        raise FileNotFoundError("Document not found")

    extension = source.suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported document format")

    created_folder = None

    with SessionLocal() as db:
        try:
            document_id = repository.create_document(db, company_id).document_id
            version = repository.create_version(
                db, company_id, document_id, source.name, extension
            )

            folder = document_dir(company_id, document_id)
            folder.mkdir(parents=True)
            created_folder = folder

            shutil.copy2(source, folder / version.stored_name)
            metadata = new_metadata(company_id, document_id, version)
            write_json(folder / "metadata.json", metadata)
        except Exception:
            db.rollback()
            if created_folder is not None:
                shutil.rmtree(created_folder)
            raise

        db.commit()
        return metadata


def upload_and_process_document(company_id, file_path):
    document_id = upload_document(company_id, file_path)["document_id"]
    return run_stages(active_path(company_id, document_id))


def retry_failed_document(company_id, document_id):
    path = active_path(company_id, document_id)
    metadata = load_metadata(path, company_id, document_id)

    if metadata["status"] != "failed":
        raise ValueError("Only failed documents can be retried")

    stage = metadata.get("failed_stage")
    if stage not in STAGES:
        raise ValueError("Invalid failed stage")

    return run_stages(path, start=stage, recovering=True)


# Later versions: the active version keeps serving answers until the new one
# is fully indexed.

def create_document_version(company_id, document_id, file_path):
    active = load_metadata(
        active_path(company_id, document_id), company_id, document_id
    )
    if active["status"] != "indexed":
        raise ValueError("Current document is not indexed")

    source = Path(file_path).expanduser()
    if not source.is_file():
        raise FileNotFoundError("Updated file not found")

    extension = source.suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Unsupported file type")

    folder = document_dir(company_id, document_id)
    created_files = []

    with SessionLocal() as db:
        try:
            version = repository.create_version(
                db, company_id, document_id, source.name, extension
            )
            path = version_path(company_id, document_id, version.version)

            if list(folder.glob(f"v{version.version}.*")) or path.exists():
                raise ValueError("Version already exists in storage")

            destination = folder / version.stored_name
            created_files += [destination, path]

            shutil.copy2(source, destination)
            metadata = new_metadata(company_id, document_id, version)
            write_json(path, metadata)
        except Exception:
            db.rollback()
            for created in created_files:
                created.unlink(missing_ok=True)
            raise

        db.commit()
        return metadata


def check_can_replace(active, version):
    if active["status"] != "indexed":
        raise ValueError("Active document is not indexed")
    if version <= active["version"]:
        raise ValueError("Version must be newer")


def replace_active_version(company_id, document_id, version):
    """Index a new version, switch to it, then drop the old version's vectors."""
    active_file = active_path(company_id, document_id)
    version_file = version_path(company_id, document_id, version)

    active = load_metadata(active_file, company_id, document_id)
    metadata = load_metadata(
        version_file, company_id, document_id, missing="Version not found"
    )
    check_can_replace(active, version)
    old_version = active["version"]

    recovering = metadata["status"] == "failed"
    for run_stage in STAGES.values():
        run_stage(metadata)
    if recovering:
        mark_recovered(metadata)

    write_json(version_path(company_id, document_id, old_version), active)
    write_json(version_file, metadata)
    save_metadata(active_file, metadata)

    cleanup_status = "completed"
    try:
        delete_document_version(company_id, document_id, old_version)
    except Exception as error:
        cleanup_status = f"Cleanup pending: {error}"

    return {
        "company_id": company_id,
        "document_id": document_id,
        "previous_version": old_version,
        "active_version": version,
        "status": "indexed",
        "chunk_count": metadata["chunk_count"],
        "embedding_count": metadata["embedding_count"],
        "cleanup_status": cleanup_status,
    }


def process_new_version(company_id, document_id, version):
    try:
        return replace_active_version(company_id, document_id, version)
    except Exception:
        # Once the new version is active, it must not be marked as failed.
        if read_json(active_path(company_id, document_id))["version"] != version:
            mark_failed(version_path(company_id, document_id, version))
        raise


def update_document(company_id, document_id, file_path):
    version = create_document_version(company_id, document_id, file_path)["version"]
    return process_new_version(company_id, document_id, version)


def retry_failed_version(company_id, document_id, version):
    active_file = active_path(company_id, document_id)
    if type(version) is not int or version < 2:
        raise ValueError("Invalid version")

    active = load_metadata(active_file, company_id, document_id)
    metadata = load_metadata(
        version_path(company_id, document_id, version),
        company_id,
        document_id,
        missing="Version not found",
    )
    if metadata["version"] != version:
        raise ValueError("Version mismatch")
    if metadata["status"] != "failed":
        raise ValueError("Only failed versions can be retried")
    check_can_replace(active, version)

    return process_new_version(company_id, document_id, version)


# Reads (from MySQL)

def format_document(db, document):
    """Describe a document using its active version, or its latest if none is active."""
    key = (document.company_id, document.document_id)

    if document.active_version is not None:
        version = repository.get_version(db, *key, document.active_version)
    else:
        version = next(iter(repository.list_versions(db, *key)), None)

    result = {
        "company_id": document.company_id,
        "document_id": document.document_id,
        "active_version": document.active_version,
        "status": document.status,
        "created_at": utc_iso(document.created_at),
        "updated_at": utc_iso(document.updated_at),
    }
    if version is None:
        return result

    for field in ("version", "original_name", "stored_name", "file_type", "status"):
        result[field] = getattr(version, field)
    for field in COUNT_FIELDS:
        if (value := getattr(version, field)) is not None:
            result[field] = value
    for field in ("uploaded_at", *TIME_FIELDS):
        if (value := getattr(version, field)) is not None:
            result[field] = utc_iso(value)
    return result


def list_documents(company_id):
    with SessionLocal() as db:
        return [
            format_document(db, document)
            for document in repository.list_documents(db, company_id)
        ]


def get_document(company_id, document_id):
    with SessionLocal() as db:
        return format_document(
            db, repository.get_document(db, company_id, document_id)
        )
