import json

from unittest.mock import patch

from app.documents.manager import (
    update_document,
    STORAGE_DIR
)


company_id = input("Enter company ID: ").strip()

document_id = input("Enter document ID: ").strip()

file_path = input("Enter updated file path: ").strip()


document_folder = (
    STORAGE_DIR / company_id / "documents"
    / document_id
)

metadata_path = document_folder / "metadata.json"


with open(metadata_path, "r", encoding="utf-8") as file:

    old_metadata = json.load(file)


old_version = old_metadata["version"]


with patch(
    "app.documents.manager.generate_embeddings"
) as mock_embeddings:

    mock_embeddings.side_effect = RuntimeError(
        "Simulated embedding failure"
    )

    try:

        update_document(
            company_id,
            document_id,
            file_path
        )

    except RuntimeError as error:

        print("\nError:", error)

        assert str(error) == "Simulated embedding failure"

    else:

        raise AssertionError(
            "Expected version processing failure"
        )

    mock_embeddings.assert_called_once()


with open(metadata_path, "r", encoding="utf-8") as file:

    active_metadata = json.load(file)


assert active_metadata["version"] == old_version

assert active_metadata["status"] == "indexed"


failed_versions = []


for path in document_folder.glob("v*_metadata.json"):

    with open(path, "r", encoding="utf-8") as file:

        metadata = json.load(file)

    if (
        metadata["version"] > old_version
        and metadata["status"] == "failed"
    ):

        failed_versions.append(metadata)


assert failed_versions


failed_metadata = max(
    failed_versions,
    key=lambda item: item["version"]
)


assert failed_metadata["failed_at"]


print("\nDocument ID:", document_id)

print("Active version:", active_metadata["version"])

print("Active status:", active_metadata["status"])

print("Failed version:", failed_metadata["version"])

print("New version status:", failed_metadata["status"])

print("Failed at:", failed_metadata["failed_at"])


print("\nVersion failure test passed successfully!")