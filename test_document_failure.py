import json

from unittest.mock import patch

from app.documents.manager import (
    upload_and_process_document,
    STORAGE_DIR
)


company_id = input("Enter company ID: ").strip()

file_path = input("Enter file path: ").strip()


with patch(
    "app.documents.manager.chunk_document"
) as mock_chunk:

    mock_chunk.side_effect = RuntimeError(
        "Simulated chunking failure"
    )

    try:

        upload_and_process_document(
            company_id,
            file_path
        )

    except RuntimeError as error:

        print("\nError:", error)

        assert str(error) == "Simulated chunking failure"

    else:

        raise AssertionError(
            "Expected document processing failure"
        )

    mock_chunk.assert_called_once()

    document_id = mock_chunk.call_args.args[1]


metadata_path = (
    STORAGE_DIR / company_id / "documents"
    / document_id / "metadata.json"
)


with open(metadata_path, "r", encoding="utf-8") as file:

    metadata = json.load(file)


print("\nDocument ID:", document_id)

print("Status:", metadata["status"])

print("Failed stage:", metadata["failed_stage"])

print("Failed at:", metadata["failed_at"])


assert metadata["status"] == "failed"

assert metadata["failed_stage"] == "chunking"

assert metadata["failed_at"]


print("\nDocument failure test passed successfully!")