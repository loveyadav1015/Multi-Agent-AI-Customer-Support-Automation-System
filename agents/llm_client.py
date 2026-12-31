import json
import os
import time
from typing import Type, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class LLMUnavailableError(RuntimeError):
    """Raised when no LLM API key is configured or all retries fail."""


def _get_client_and_model():
    """Return an OpenAI-compatible client (OpenAI or Gemini) and model name."""
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()

    if not openai_key and not gemini_key:
        raise LLMUnavailableError("Neither OPENAI_API_KEY nor GEMINI_API_KEY is set.")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise LLMUnavailableError("openai package is not installed.") from exc

    if openai_key:
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        return OpenAI(api_key=openai_key, timeout=20.0, max_retries=0), model

    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    return (
        OpenAI(
            api_key=gemini_key,
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            timeout=20.0,
            max_retries=0,
        ),
        model,
    )


def call_structured_llm(
    system_prompt: str,
    user_prompt: str,
    schema: Type[T],
    max_retries: int = 2,
) -> T:
    """Call the configured LLM and validate the JSON response against a Pydantic schema."""
    client, model = _get_client_and_model()
    schema_json = json.dumps(schema.model_json_schema(), indent=2)
    full_system = (
        f"{system_prompt}\n\n"
        f"You MUST respond with valid JSON matching this Pydantic schema:\n{schema_json}"
    )

    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": full_system},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            content = response.choices[0].message.content or "{}"
            return schema.model_validate_json(content)
        except (ValidationError, json.JSONDecodeError, Exception) as exc:
            last_error = exc
            if attempt < max_retries:
                time.sleep(0.5 * (2**attempt))

    raise LLMUnavailableError(f"LLM call failed after {max_retries + 1} attempts: {last_error}")
