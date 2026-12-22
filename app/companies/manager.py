import json
import shutil
import re

from pathlib import Path
from datetime import timezone

from app.database.connection import SessionLocal
from app.database.company_repository import create_company


BASE_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BASE_DIR / "storage"


def register_company(company_name):

    company_path = None
    folder_created = False

    with SessionLocal() as db:

        try:

            company = create_company(
                db, company_name
            )

            company_id = company.company_id

            company_path = STORAGE_DIR / company_id

            company_path.mkdir(
                parents=True,
                exist_ok=False
            )

            folder_created = True

            (company_path / "documents").mkdir()
            (company_path / "processed").mkdir()

            company_data = {
                "company_id": company_id,
                "company_name": company.company_name,
                "status": company.status,
                "created_at": company.created_at.replace(
                    tzinfo=timezone.utc
                ).isoformat()
            }

            metadata_path = company_path / "metadata.json"

            with open(
                metadata_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    company_data,
                    file,
                    indent=4
                )

        except Exception:

            db.rollback()

            if folder_created:
                shutil.rmtree(company_path)

            raise

        db.commit()

        return company_data


def list_companies():

    companies = []

    for company_path in STORAGE_DIR.glob("company_*"):

        metadata_path = company_path / "metadata.json"

        if not metadata_path.is_file():
            continue

        with open(metadata_path, "r", encoding="utf-8") as file:
            metadata = json.load(file)

        companies.append(metadata)

    return companies


def get_company(company_id):

    if not re.fullmatch(r"company_[a-f0-9]{32}", company_id):
        raise ValueError("Invalid company ID")

    metadata_path = STORAGE_DIR / company_id / "metadata.json"

    if not metadata_path.is_file():
        raise FileNotFoundError("Company not found")

    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    return metadata