import json
from typing import Any, Type
from urllib.parse import quote
import httpx
import jsonschema
from pydantic import BaseModel, ValidationError
from app.core.config import settings
from app.llm.offline import parse_order_text
from app.llm.schemas import OrderExtraction

class LLMError(RuntimeError):
    pass

def _configured_provider() -> tuple[str, str | None]:
    provider = settings.llm_provider
    key = {
        "gemini": settings.gemini_api_key,
        "openai": settings.openai_api_key,
        "anthropic": settings.anthropic_api_key,
        "offline": "",
    }[provider]
    if provider == "offline" or not key.strip():
        return "offline", None
    return provider, key

def llm_status() -> dict[str, str]:
    provider, _ = _configured_provider()
    if provider == "offline":
        return {"provider": "offline", "label": "Offline parser (no LLM key)"}
    return {"provider": provider, "label": f"LLM provider: {provider}"}

def _schema_document(json_schema: Any) -> dict:
    if isinstance(json_schema, type) and issubclass(json_schema, BaseModel):
        return json_schema.model_json_schema()
    if isinstance(json_schema, dict):
        return json_schema
    raise TypeError("json_schema must be a Pydantic model class or JSON Schema object")

def _validated_dict(value: Any, schema: Any) -> dict:
    if isinstance(schema, type) and issubclass(schema, BaseModel):
        parsed = schema.model_validate(value)
        return parsed.model_dump(mode="json")
    jsonschema.validate(instance=value, schema=schema)
    if not isinstance(value, dict):
        raise ValueError("Structured output must be a JSON object")
    return value

def _inline_refs(schema: dict) -> dict:
    definitions = schema.get("$defs", {})
    def resolve(node: Any) -> Any:
        if isinstance(node, list):
            return [resolve(item) for item in node]
        if not isinstance(node, dict):
            return node
        ref = node.get("$ref")
        if ref:
            key = ref.rsplit("/", 1)[-1]
            if key not in definitions:
                raise LLMError(f"Unsupported schema reference: {ref}")
            replacement = resolve(definitions[key])
            replacement.update({k: resolve(v) for k, v in node.items() if k != "$ref"})
            return replacement
        return {key: resolve(value) for key, value in node.items() if key != "$defs"}
    return resolve(schema)

def _strict_openai_schema(schema: dict) -> dict:
    def normalize(node: Any) -> Any:
        if isinstance(node, list):
            return [normalize(item) for item in node]
        if not isinstance(node, dict):
            return node
        updated = {key: normalize(value) for key, value in node.items()}
        if updated.get("type") == "object":
            properties = updated.get("properties", {})
            updated["required"] = list(properties)
            updated["additionalProperties"] = False
        return updated
    return normalize(schema)

def _portable_schema(schema: dict) -> dict:
    unsupported = {"title", "default", "minLength", "maxLength", "minItems", "maxItems", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"}
    def normalize(node: Any) -> Any:
        if isinstance(node, list):
            return [normalize(item) for item in node]
        if not isinstance(node, dict):
            return node
        return {key: normalize(value) for key, value in node.items() if key not in unsupported}
    return normalize(schema)

class _Provider:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.timeout = httpx.Timeout(settings.llm_timeout_seconds, connect=min(5.0, settings.llm_timeout_seconds))

    def request(self, system: str, prompt: str, schema: dict) -> dict:
        raise NotImplementedError

    def _post(self, url: str, *, headers: dict, payload: dict) -> dict:
        try:
            response = httpx.post(url, headers=headers, json=payload, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except httpx.TimeoutException as exc:
            raise LLMError("The language model request timed out") from exc
        except httpx.HTTPStatusError as exc:
            raise LLMError(f"Language model returned HTTP {exc.response.status_code}") from exc
        except (httpx.HTTPError, json.JSONDecodeError) as exc:
            raise LLMError("Could not reach or parse the language model response") from exc

class _GeminiProvider(_Provider):
    def request(self, system: str, prompt: str, schema: dict) -> dict:
        model = quote(settings.gemini_model, safe="-")
        data = self._post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": self.api_key},
            payload={
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema},
            },
        )
        try:
            content = data["candidates"][0]["content"]["parts"]
            text = "".join(part.get("text", "") for part in content)
            return json.loads(text)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise LLMError("Gemini did not return a structured JSON object") from exc

class _OpenAIProvider(_Provider):
    def request(self, system: str, prompt: str, schema: dict) -> dict:
        data = self._post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            payload={
                "model": settings.openai_model,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}],
                "response_format": {"type": "json_schema", "json_schema": {"name": "structured_output", "strict": True, "schema": schema}},
            },
        )
        try:
            choice = data["choices"][0]["message"]
            if choice.get("refusal"):
                raise LLMError("The language model refused the request")
            return json.loads(choice["content"])
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise LLMError("OpenAI did not return a structured JSON object") from exc

class _AnthropicProvider(_Provider):
    def request(self, system: str, prompt: str, schema: dict) -> dict:
        data = self._post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
            payload={
                "model": settings.anthropic_model,
                "max_tokens": 2048,
                "system": system,
                "messages": [{"role": "user", "content": prompt}],
                "output_config": {"format": {"type": "json_schema", "schema": schema}},
            },
        )
        try:
            text = "".join(block.get("text", "") for block in data["content"] if block.get("type") == "text")
            return json.loads(text)
        except (KeyError, TypeError, json.JSONDecodeError) as exc:
            raise LLMError("Anthropic did not return a structured JSON object") from exc

def generate_structured(system: str, prompt: str, json_schema: Any) -> dict:
    schema = _schema_document(json_schema)
    provider_name, api_key = _configured_provider()
    if provider_name == "offline":
        if json_schema is not OrderExtraction:
            raise LLMError("Offline parser currently supports order extraction only")
        return _validated_dict(parse_order_text(prompt).model_dump(mode="json"), json_schema)
    provider_class = {"gemini": _GeminiProvider, "openai": _OpenAIProvider, "anthropic": _AnthropicProvider}[provider_name]
    provider = provider_class(api_key or "")
    schema = _portable_schema(_inline_refs(schema))
    if provider_name == "openai":
        schema = _strict_openai_schema(schema)
    correction = ""
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            result = provider.request(system + correction, prompt, schema)
            return _validated_dict(result, json_schema)
        except (LLMError, ValidationError, jsonschema.ValidationError, ValueError) as exc:
            last_error = exc
            if attempt == 0:
                correction = f"\nYour previous response failed validation ({type(exc).__name__}). Return a corrected response that matches the supplied schema exactly."
    raise LLMError("Structured extraction failed after one retry") from last_error
