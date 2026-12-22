import os
import time
import httpx
import logging

from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors


BASE_DIR = Path(__file__).resolve().parents[2]

LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=str(LOG_DIR / "api_errors.log"),
    level=logging.WARNING,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)

load_dotenv(BASE_DIR / ".env")


api_key = os.getenv("GEMINI_API_KEY")

model_name = os.getenv("GEMINI_MODEL")


if not api_key:
    raise ValueError("Gemini API key is not found")

if not model_name:
    raise ValueError("Gemini model is not configured")


client = genai.Client(api_key=api_key)


def generate_response(messages, max_new_tokens=150):

    system_prompt = ""
    user_prompt = ""

    for message in messages:

        if message["role"] == "system":

            system_prompt = message["content"]

        elif message["role"] == "user":

            user_prompt = message["content"]

    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=max_new_tokens,
            temperature=0.0
        )
    )

    if not response.text:

        raise ValueError("Gemini returned an empty response")

    return response.text.strip()


class AIServiceUnavailableError(RuntimeError):
    pass


class AIServiceConfigurationError(RuntimeError):
    pass


def generate_response_with_retry(messages, max_new_tokens=150):

    max_attempts = 3

    retryable_errors = {429, 500, 502, 503, 504}

    for attempt in range(max_attempts):

        try:

            return generate_response(
                messages,
                max_new_tokens=max_new_tokens
            )

        except errors.APIError as error:

            error_code = error.code

            if error_code in {400, 401, 403, 404}:

                logger.error(
                    f"API configuration error: {error_code}"
                )

                raise AIServiceConfigurationError(
                    f"AI service request failed with code {error_code}."
                ) from error

            if error_code not in retryable_errors:

                logger.error(
                    f"Unhandled API error: {error_code}"
                )

                raise

            if attempt == max_attempts - 1:

                logger.error(
                    f"API error {error_code}. All attempts failed."
                )

                raise AIServiceUnavailableError(
                    "AI service is temporarily unavailable."
                ) from error

            delay = 2 ** (attempt + 1)

            logger.warning(
                f"API error {error_code}. "
                f"Retrying in {delay} seconds..."
            )

            print(
                f"API error {error_code}. "
                f"Retrying in {delay} seconds..."
            )

            time.sleep(delay)

        except (httpx.NetworkError, httpx.TimeoutException) as error:

            if attempt == max_attempts - 1:

                logger.error(
                    "Network error. All attempts failed."
                )

                raise AIServiceUnavailableError(
                    "AI service network connection failed."
                ) from error

            delay = 2 ** (attempt + 1)

            logger.warning(
                f"Network error. Retrying in {delay} seconds..."
            )

            print(
                f"Network error. Retrying in {delay} seconds..."
            )

            time.sleep(delay)