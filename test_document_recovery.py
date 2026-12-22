import json

from app.documents.manager import (
    retry_failed_document,
    STORAGE_DIR
)


company_id = input("Enter company ID: ").strip()

document_id = input("Enter failed document ID: ").strip()


result = retry_failed_document(company_id, document_id)


metadata_path = (
    STORAGE_DIR / company_id / "documents"
    / document_id / "metadata.json"
)


with open(metadata_path, "r", encoding="utf-8") as file:

    metadata = json.load(file)


print("\nDocument ID:", metadata["document_id"])

print("Status:", metadata["status"])

print("Recovered at:", metadata["recovered_at"])

print("Embedding count:", result["embedding_count"])


assert metadata["status"] == "indexed"

assert metadata["document_id"] == document_id

assert "failed_stage" not in metadata

assert "failed_at" not in metadata

assert metadata["recovered_at"]

assert result["embedding_count"] > 0


print("\nDocument recovery test passed successfully!")