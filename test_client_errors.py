from unittest.mock import patch
from google.genai import errors
from app.rag.pipeline import answer_question


company_id = input("Enter company ID: ").strip()

question = "What is the warranty period for laptops?"


client_errors = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Permission Denied",
    404: "Not Found"
}


for error_code, error_message in client_errors.items():

    print(f"\n--- Testing API Error {error_code} ---")

    simulated_error = errors.APIError(
        error_code,
        {
            "error": {
                "code": error_code,
                "message": error_message
            }
        }
    )

    with patch(
        "app.llm.gemini.generate_response"
    ) as mock_response:

        mock_response.side_effect = simulated_error

        result = answer_question(company_id, question)

        print("AI:", result["answer"])

        print("Status:", result.get("status"))

        print("Total attempts:", mock_response.call_count)

        assert result["status"] == "service_configuration_error"

        assert mock_response.call_count == 1

        assert result["sources"] == []

        print("Test passed successfully!")


print("\nAll client-side error tests passed!")