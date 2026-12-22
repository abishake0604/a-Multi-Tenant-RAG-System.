from unittest.mock import patch
from google.genai import errors
from app.rag.pipeline import answer_question


company_id = input("Enter company ID: ").strip()

question = "What is the warranty period for laptops?"


simulated_error = errors.APIError(
    503,
    {
        "error": {
            "code": 503,
            "message": "Service temporarily unavailable",
            "status": "UNAVAILABLE"
        }
    }
)


with patch(
    "app.llm.gemini.generate_response"
) as mock_response:

    mock_response.side_effect = simulated_error

    result = answer_question(company_id, question)

    print("\nCustomer:", question)

    print("\nAI:", result["answer"])

    print("\nStatus:", result.get("status"))

    print("Total attempts:", mock_response.call_count)

    print("Sources:", result["sources"])

    assert result["status"] == "service_unavailable"

    assert mock_response.call_count == 3

    assert result["sources"] == []

    print("\nTest passed successfully!")