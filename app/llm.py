"""The single place that calls Gemini."""
import os

import httpx2
from google import genai
from google.genai import types
from google.genai.errors import APIError

# The SDK has no timeout by default, so a stalled request would hang the chat.
HTTP_OPTIONS = types.HttpOptions(
    timeout=15_000,  # milliseconds
    retry_options=types.HttpRetryOptions(attempts=2),
)


class LLMUnavailable(Exception):
    """Gemini timed out, hit its rate limit or is down."""

    def __init__(self, error):
        super().__init__(str(error))
        self.rate_limited = getattr(error, "code", None) == 429


def ask_json(system_prompt, content, schema):
    """Return Gemini's reply as an instance of schema (a pydantic model), or None."""
    config = types.GenerateContentConfig(
        system_instruction=system_prompt,
        temperature=0,
        response_mime_type="application/json",
        response_schema=schema,
    )
    try:
        with genai.Client(
            api_key=os.environ["GEMINI_API_KEY"], http_options=HTTP_OPTIONS
        ) as client:
            response = client.models.generate_content(
                model=os.environ["LLM_MODEL"], contents=content, config=config
            )
    except (APIError, httpx2.HTTPError) as error:
        raise LLMUnavailable(error) from error
    return response.parsed
