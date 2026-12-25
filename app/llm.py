"""Gemini client with retries."""
import logging
import os
import time

import httpx
from google import genai
from google.genai import errors, types

from app.config import LOG_DIR

LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=str(LOG_DIR / "api_errors.log"),
    level=logging.WARNING,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

api_key = os.getenv("GEMINI_API_KEY")
model_name = os.getenv("GEMINI_MODEL")

if not api_key:
    raise ValueError("Gemini API key is not found")
if not model_name:
    raise ValueError("Gemini model is not configured")

client = genai.Client(api_key=api_key)

MAX_ATTEMPTS = 3
CONFIGURATION_ERRORS = {400, 401, 403, 404}
RETRYABLE_ERRORS = {429, 500, 502, 503, 504}


class AIServiceUnavailableError(RuntimeError):
    pass


class AIServiceConfigurationError(RuntimeError):
    pass


def generate_response(messages, max_new_tokens=150):
    prompts = {message["role"]: message["content"] for message in messages}

    response = client.models.generate_content(
        model=model_name,
        contents=prompts.get("user", ""),
        config=types.GenerateContentConfig(
            system_instruction=prompts.get("system", ""),
            max_output_tokens=max_new_tokens,
            temperature=0.0,
        ),
    )
    if not response.text:
        raise ValueError("Gemini returned an empty response")
    return response.text.strip()


def generate_response_with_retry(messages, max_new_tokens=150):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            return generate_response(messages, max_new_tokens=max_new_tokens)
        except errors.APIError as error:
            if error.code in CONFIGURATION_ERRORS:
                logger.error("API configuration error: %s", error.code)
                raise AIServiceConfigurationError(
                    f"AI service request failed with code {error.code}."
                ) from error
            if error.code not in RETRYABLE_ERRORS:
                logger.error("Unhandled API error: %s", error.code)
                raise
            cause, reason = error, f"API error {error.code}"
        except (httpx.NetworkError, httpx.TimeoutException) as error:
            cause, reason = error, "Network error"

        if attempt == MAX_ATTEMPTS:
            logger.error("%s. All attempts failed.", reason)
            raise AIServiceUnavailableError(
                "AI service is temporarily unavailable."
            ) from cause

        delay = 2 ** attempt
        logger.warning("%s. Retrying in %s seconds...", reason, delay)
        time.sleep(delay)
