from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)

company_id = "company_d3a2c84c47134d4fa66a636db42f5db1"
document_id = "doc_98c2da065be141aea51482a28a4188d2"

base_url = f"/companies/{company_id}/documents/{document_id}"


# Test 1: Failed document recovery

with patch("app.main.retry_failed_document") as mock_retry:

    mock_retry.return_value = {
        "document_id": document_id,
        "status": "indexed"
    }

    response = client.post(f"{base_url}/retry")

    assert response.status_code == 200
    assert response.json()["status"] == "indexed"

    mock_retry.assert_called_once_with(
        company_id,
        document_id
    )

    print("Test 1: Document recovery API passed")


# Test 2: Failed version recovery

with patch("app.main.retry_failed_version") as mock_retry:

    mock_retry.return_value = {
        "document_id": document_id,
        "previous_version": 3,
        "active_version": 4,
        "status": "indexed"
    }

    response = client.post(
        f"{base_url}/versions/4/retry"
    )

    assert response.status_code == 200
    assert response.json()["active_version"] == 4
    assert response.json()["status"] == "indexed"

    mock_retry.assert_called_once_with(
        company_id,
        document_id,
        4
    )

    print("Test 2: Version recovery API passed")


print("\nAll recovery API tests passed!")