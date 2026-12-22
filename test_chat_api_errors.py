from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)

company_id = "company_d3a2c84c47134d4fa66a636db42f5db1"

url = f"/companies/{company_id}/chat"

request_data = {
    "question": "What is React Native?"
}


# Test 1: AI service unavailable

with patch("app.main.answer_question") as mock_answer:

    mock_answer.return_value = {
        "company_id": company_id,
        "question": request_data["question"],
        "answer": "I'm sorry, our service is temporarily unavailable. Please try again shortly.",
        "sources": [],
        "status": "service_unavailable"
    }

    response = client.post(url, json=request_data)

    assert response.status_code == 503

    assert response.json()["detail"] == (
        mock_answer.return_value["answer"]
    )

    mock_answer.assert_called_once_with(
        company_id,
        request_data["question"]
    )

    print("Test 1: AI service unavailable - PASSED")


# Test 2: AI service configuration error

with patch("app.main.answer_question") as mock_answer:

    mock_answer.return_value = {
        "company_id": company_id,
        "question": request_data["question"],
        "answer": "I'm sorry, our AI service is currently unavailable. Please contact support.",
        "sources": [],
        "status": "service_configuration_error"
    }

    response = client.post(url, json=request_data)

    assert response.status_code == 503

    assert response.json()["detail"] == (
        mock_answer.return_value["answer"]
    )

    mock_answer.assert_called_once_with(
        company_id,
        request_data["question"]
    )

    print("Test 2: AI configuration error - PASSED")


print("\nAll Chat API error tests passed!")