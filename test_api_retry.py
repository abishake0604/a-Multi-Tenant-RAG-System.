from unittest.mock import patch
from google.genai import errors

from app.llm.gemini import (
    generate_response_with_retry,
    AIServiceConfigurationError
)

messages = [
    {
        "role": "user",
        "content": "What is the return policy?"
    }
]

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

    mock_response.side_effect = [
        simulated_error,
        simulated_error,
        "AI response generated successfully!"
    ]

    try:

        result = generate_response_with_retry(messages)

        print("\nFinal response:", result)

        print("Total attempts:", mock_response.call_count)

    except Exception as error:

        print("Error:", error)


print("\n--- Test 2: All attempts fail ---")

with patch(
    "app.llm.gemini.generate_response"
) as mock_response:

    mock_response.side_effect = [
        simulated_error,
        simulated_error,
        simulated_error
    ]

    try:

        result = generate_response_with_retry(messages)

        print("Unexpected success:", result)

    except RuntimeError as error:

        print("Error:", error)

        print("Total attempts:", mock_response.call_count)


print("\n--- Test 3: Non-retryable error ---")

authentication_error = errors.APIError(
    401,
    {
        "error": {
            "code": 401,
            "message": "Invalid authentication",
            "status": "UNAUTHENTICATED"
        }
    }
)

with patch(
    "app.llm.gemini.generate_response"
) as mock_response:

    mock_response.side_effect = authentication_error

    try:

        result = generate_response_with_retry(messages)

        print("Unexpected success:", result)

    except AIServiceConfigurationError as error:

        print("Error:", error)

        print("Total attempts:", mock_response.call_count)

        assert mock_response.call_count == 1

        print("Test passed successfully!")