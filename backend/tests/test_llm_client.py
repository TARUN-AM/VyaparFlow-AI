import pytest
from app.llm import client
from app.llm.client import LLMError, generate_structured
from app.llm.schemas import OrderExtraction

def test_missing_provider_key_uses_explicit_offline_parser(monkeypatch):
    monkeypatch.setattr(client, "_configured_provider", lambda: ("offline", None))
    result = generate_structured("Extract order", "2 kg rice", OrderExtraction)
    assert result["items"][0]["product_text"] == "rice"
    assert result["items"][0]["quantity"] == "2"

def test_invalid_provider_output_is_retried_once_and_then_validated(monkeypatch):
    calls = []
    monkeypatch.setattr(client, "_configured_provider", lambda: ("openai", "test-key"))
    class FakeProvider:
        def __init__(self, api_key):
            assert api_key == "test-key"
        def request(self, system, prompt, schema):
            calls.append(system)
            if len(calls) == 1:
                return {"language": "en"}
            return {"language": "en", "items": [{"product_text": "rice", "quantity": "2", "unit": "kg"}], "needs_clarification": False, "clarification_question": None}
    monkeypatch.setattr(client, "_OpenAIProvider", FakeProvider)
    result = generate_structured("Extract", "2 kg rice", OrderExtraction)
    assert len(calls) == 2
    assert "failed validation" in calls[1]
    assert result["items"][0]["quantity"] == "2"

def test_repeated_invalid_provider_output_fails_clearly(monkeypatch):
    calls = []
    monkeypatch.setattr(client, "_configured_provider", lambda: ("openai", "test-key"))
    class InvalidProvider:
        def __init__(self, api_key):
            pass
        def request(self, system, prompt, schema):
            calls.append(1)
            return {"language": "en"}
    monkeypatch.setattr(client, "_OpenAIProvider", InvalidProvider)
    with pytest.raises(LLMError, match="after one retry"):
        generate_structured("Extract", "2 kg rice", OrderExtraction)
    assert len(calls) == 2
