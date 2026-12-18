"""Shared pytest fixtures. No test reaches a real model provider."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace

import httpx
import openai
import pytest
from fastapi.testclient import TestClient

import app.main
from app.services import llm

_PROVIDER_ENV = (
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    "VLLM_API_KEY",
    "PRIVACY_MODE",
    "LLM_MOCK",
)


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch):
    for name in _PROVIDER_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("VLLM_BASE_URL", "http://127.0.0.1:9/v1")
    llm.cache_clear()
    yield
    llm.cache_clear()


def _fake_response(content: str):
    msg = SimpleNamespace(content=content, tool_calls=None)
    return SimpleNamespace(choices=[SimpleNamespace(message=msg)])


def rate_limit_error() -> openai.RateLimitError:
    req = httpx.Request("POST", "https://api.example/v1/chat/completions")
    resp = httpx.Response(429, request=req)
    return openai.RateLimitError("rate limited", response=resp, body=None)


def timeout_error() -> openai.APITimeoutError:
    req = httpx.Request("POST", "https://api.example/v1/chat/completions")
    return openai.APITimeoutError(request=req)


@dataclass
class FakeRouter:
    calls: list[str] = field(default_factory=list)
    behaviour: dict[str, object] = field(default_factory=dict)


@pytest.fixture
def llm_mock(monkeypatch):
    """Replace llm._client with a deterministic fake across tiers."""
    monkeypatch.setenv("GROQ_API_KEY", "test-groq")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini")
    fake = FakeRouter()

    def fake_client(base_url: str, key: str, timeout: float):
        if "groq.com" in base_url:
            tier = "groq"
        elif "googleapis" in base_url:
            tier = "gemini"
        else:
            tier = "local"

        class _Completions:
            def create(self, **kwargs):
                fake.calls.append(tier)
                outcome = fake.behaviour.get(tier, f"{tier} ok")
                if isinstance(outcome, Exception):
                    raise outcome
                return _fake_response(str(outcome))

        return SimpleNamespace(chat=SimpleNamespace(completions=_Completions()))

    monkeypatch.setattr(llm, "_client", fake_client)
    return fake


@pytest.fixture
def client():
    with TestClient(app.main.app) as c:
        yield c
