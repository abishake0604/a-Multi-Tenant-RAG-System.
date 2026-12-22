import json

from app.documents.manager import (
    retry_failed_version,
    STORAGE_DIR
)

company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()

version = int(input("Enter failed version: "))

result = retry_failed_version(
    company_id,
    document_id,
    version
)

metadata_path = (
    STORAGE_DIR / company_id / "documents"
    / document_id / "metadata.json"
)

with open(metadata_path, "r", encoding="utf-8") as file:
    metadata = json.load(file)

print("\nDocument ID:", document_id)
print("Previous version:", result["previous_version"])
print("Active version:", metadata["version"])
print("Status:", metadata["status"])
print("Recovered at:", metadata["recovered_at"])
print("Embedding count:", result["embedding_count"])
print("Cleanup status:", result["cleanup_status"])

assert metadata["version"] == version
assert metadata["status"] == "indexed"
assert "failed_at" not in metadata
assert metadata["recovered_at"]
assert result["embedding_count"] > 0
assert result["cleanup_status"] == "completed"

print("\nVersion recovery test passed successfully!")