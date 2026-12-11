from types import SimpleNamespace

import pytest
from google.genai import errors

from app import config, llm


def test_gemini_retries_transient_503_then_succeeds(monkeypatch):
    calls = []
    sleeps = []

    class FakeModels:
        def generate_content(self, **kwargs):
            calls.append(1)
            if len(calls) < 3:
                raise errors.ServerError(503, {"error": {"code": 503, "message": "busy", "status": "UNAVAILABLE"}})
            return SimpleNamespace(
                text="ok",
                usage_metadata=SimpleNamespace(prompt_token_count=4, candidates_token_count=1, thoughts_token_count=1),
            )

    class FakeClient:
        models = FakeModels()

    from google import genai
    monkeypatch.setattr(genai, "Client", FakeClient)
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(llm, "LLM_PROVIDER", "gemini")

    seen = []
    llm.set_trace_hook(seen.append)
    try:
        res = llm.generate("sys", "user", 50)
    finally:
        llm.set_trace_hook(None)

    assert res == {"text": "ok", "input_tokens": 4, "output_tokens": 2}
    assert len(calls) == 3 and sleeps == [5, 15]
    assert len(seen) == 1 and seen[0]["response_text"] == "ok"


def test_gemini_does_not_retry_client_404(monkeypatch):
    sleeps = []

    class FakeModels:
        def generate_content(self, **kwargs):
            raise errors.ClientError(404, {"error": {"code": 404, "message": "missing", "status": "NOT_FOUND"}})

    class FakeClient:
        models = FakeModels()

    from google import genai
    monkeypatch.setattr(genai, "Client", FakeClient)
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)
    monkeypatch.setattr(llm, "LLM_PROVIDER", "gemini")

    with pytest.raises(errors.ClientError):
        llm.generate("sys", "user", 50)
    assert sleeps == []


def test_gemini_does_not_retry_daily_quota_429(monkeypatch):
    sleeps = []

    class FakeModels:
        def generate_content(self, **kwargs):
            raise errors.ClientError(429, {
                "error": {"code": 429, "message": "Requests per day limit exceeded", "status": "RESOURCE_EXHAUSTED"}
            })

    class FakeClient:
        models = FakeModels()

    from google import genai
    monkeypatch.setattr(genai, "Client", FakeClient)
    monkeypatch.setattr(llm.time, "sleep", sleeps.append)
    monkeypatch.setattr(llm, "LLM_PROVIDER", "gemini")

    with pytest.raises(errors.ClientError):
        llm.generate("sys", "user", 50)
    assert sleeps == []
