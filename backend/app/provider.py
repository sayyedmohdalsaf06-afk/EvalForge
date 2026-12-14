"""Groq adapter. Provider failures are sanitized before they are stored."""
import httpx


class ProviderError(Exception):
    pass


class GroqProvider:
    def __init__(self, key: str, model: str):
        self.key = key
        self.model = model

    def generate(self, messages: list[dict]):
        if not self.key or not self.model:
            raise ProviderError("Groq API key or model is not configured.")
        try:
            response = httpx.post("https://api.groq.com/openai/v1/chat/completions", headers={"Authorization": f"Bearer {self.key}"}, json={"model": self.model, "messages": messages, "temperature": 0}, timeout=45)
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise ValueError("empty response")
            usage = data.get("usage") or {}
            return content, usage.get("prompt_tokens"), usage.get("completion_tokens")
        except httpx.HTTPStatusError as exc:
            raise ProviderError(f"Groq request failed (HTTP {exc.response.status_code}).") from None
        except (httpx.RequestError, ValueError, KeyError, IndexError, TypeError):
            raise ProviderError("Groq request failed or returned an invalid response.") from None
