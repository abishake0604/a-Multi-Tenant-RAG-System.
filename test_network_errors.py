import httpx

from unittest.mock import patch
from app.rag.pipeline import answer_question


company_id = input("Enter company ID: ").strip()

question = "What is the warranty period for laptops?"


network_errors = {
    "Connection Error": httpx.ConnectError(
        "Connection failed"
    ),

    "Timeout Error": httpx.ReadTimeout(
        "Request timed out"
    )
}


for error_name, simulated_error in network_errors.items():

    print(f"\n--- Testing {error_name} ---")

    with patch(
        "app.llm.gemini.generate_response"
    ) as mock_response:

        mock_response.side_effect = simulated_error

        result = answer_question(company_id, question)

        print("AI:", result["answer"])

        print("Status:", result.get("status"))

        print("Total attempts:", mock_response.call_count)

        assert result["status"] == "service_unavailable"

        assert mock_response.call_count == 3

        assert result["sources"] == []

        print("Test passed successfully!")


print("\nAll network error tests passed!")