import json
from typing import Any, Protocol

import httpx


class AIProviderError(Exception):
    """Base error for LLM provider failures (never contains secrets)."""

    def __init__(self, message: str, status_code: int = 503) -> None:
        super().__init__(message)
        self.status_code = status_code


class AIConfigurationError(AIProviderError):
    """Raised when Gemini API key or auth configuration is missing/invalid."""


class AITimeoutError(AIProviderError):
    """Raised when an upstream LLM call exceeds the configured timeout."""


class AIQuotaError(AIProviderError):
    """Raised when upstream Gemini quota or rate limit is reached."""


class AIMalformedResponseError(AIProviderError):
    """Raised when the model returns non-JSON or unparseable content."""


class LLMProvider(Protocol):
    """Provider-agnostic interface so Gemini can be swapped cleanly in the future."""

    async def generate_json(
        self,
        *,
        system_instruction: str,
        user_payload: str,
    ) -> dict[str, Any]: ...


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 3:
            cleaned = "\n".join(lines[1:-1]).strip()
    parsed = json.loads(cleaned)
    if not isinstance(parsed, dict):
        raise ValueError("Expected JSON object from model.")
    return parsed


class GeminiRestProvider:
    """Async REST client for Google Gemini generateContent with strict timeouts."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str,
        base_url: str,
        timeout_seconds: float,
    ) -> None:
        self._api_key = api_key.strip()
        self._model = model.strip()
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    async def generate_json(
        self,
        *,
        system_instruction: str,
        user_payload: str,
    ) -> dict[str, Any]:
        if not self._api_key:
            raise AIConfigurationError(
                "Gemini API key is not configured on the backend.",
                status_code=503,
            )

        url = f"{self._base_url}/models/{self._model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }
        body = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"role": "user", "parts": [{"text": user_payload}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.1,
            },
        }

        try:
            async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
                response = await client.post(url, headers=headers, json=body)
        except httpx.TimeoutException as exc:
            raise AITimeoutError(
                "AI assistant request timed out.",
                status_code=504,
            ) from exc
        except httpx.HTTPError as exc:
            raise AIProviderError(
                f"AI provider connection failed ({exc.__class__.__name__}).",
                status_code=503,
            ) from exc

        if response.status_code in (401, 403):
            raise AIConfigurationError(
                "AI provider rejected backend authentication.",
                status_code=503,
            )
        if response.status_code == 429:
            raise AIQuotaError(
                "AI provider quota or rate limit reached.",
                status_code=503,
            )
        if response.status_code >= 400:
            raise AIProviderError(
                f"AI provider returned HTTP {response.status_code}.",
                status_code=503,
            )

        try:
            payload = response.json()
            candidates = payload.get("candidates") or []
            parts = candidates[0]["content"]["parts"]
            raw_text = "".join(part.get("text", "") for part in parts)
            return _extract_json_object(raw_text)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AIMalformedResponseError(
                "AI provider returned a malformed or non-JSON response.",
                status_code=502,
            ) from exc
