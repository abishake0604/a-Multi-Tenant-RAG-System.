"""Company registration and lookup in storage."""
import shutil
from datetime import timezone

from app import repository
from app.database import SessionLocal
from app.storage import company_dir, read_json, write_json


def register_company(company_name):
    """Create the database row and the storage folder together, or neither."""
    company_path = None

    with SessionLocal() as db:
        try:
            company = repository.create_company(db, company_name)

            path = company_dir(company.company_id)
            path.mkdir(parents=True)
            company_path = path
            (path / "documents").mkdir()
            (path / "processed").mkdir()

            metadata = {
                "company_id": company.company_id,
                "company_name": company.company_name,
                "status": company.status,
                "created_at": company.created_at.replace(tzinfo=timezone.utc).isoformat(),
            }
            write_json(path / "metadata.json", metadata)
        except Exception:
            db.rollback()
            if company_path is not None:
                shutil.rmtree(company_path)
            raise

        db.commit()
        return metadata


def get_company(company_id):
    metadata_path = company_dir(company_id) / "metadata.json"

    if not metadata_path.is_file():
        raise FileNotFoundError("Company not found")
    return read_json(metadata_path)
