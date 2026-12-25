"""Company and document files on disk: IDs, folder layout and JSON metadata."""
import json
import os
import re
from datetime import datetime, timezone

from app.config import STORAGE_DIR


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def validate_company_id(company_id):
    if not re.fullmatch(r"company_[a-f0-9]{32}", company_id):
        raise ValueError("Invalid company ID")


def validate_document_id(document_id):
    if not re.fullmatch(r"doc_[a-f0-9]{32}", document_id):
        raise ValueError("Invalid document ID")


def company_dir(company_id):
    validate_company_id(company_id)
    return STORAGE_DIR / company_id


def document_dir(company_id, document_id):
    company_path = company_dir(company_id)
    validate_document_id(document_id)
    return company_path / "documents" / document_id


def processed_dir(company_id, document_id):
    company_path = company_dir(company_id)
    validate_document_id(document_id)
    return company_path / "processed" / document_id


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, data):
    """Write through a temporary file so readers never see a partial file."""
    temporary_path = path.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps(data, indent=4, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(temporary_path, path)
