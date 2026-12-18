"""Tests for 3-tier LLM router: fallback, Privacy Mode, mock mode, and TTL cache."""

import pytest

from app.services import llm
from tests.conftest import rate_limit_error, timeout_error

MSG = [{"role": "user", "content": "check clause"}]


def test_tier_order_default_and_privacy(monkeypatch):
    assert llm.tier_order() == ("groq", "gemini", "local")
    assert llm.tier_order(privacy_mode=True) == ("local",)
    monkeypatch.setenv("PRIVACY_MODE", "1")
    assert llm.tier_order() == ("local",)


def test_premium_model_override(monkeypatch):
    monkeypatch.delenv("GEMINI_PREMIUM_MODEL", raising=False)
    assert llm.premium_model() == llm.DEFAULT_PREMIUM_MODEL
    monkeypatch.setenv("GEMINI_PREMIUM_MODEL", "custom-gemini")
    assert llm.premium_model() == "custom-gemini"


def test_groq_first_and_fallbacks(llm_mock):
    res = llm.chat(MSG)
    assert (res.tier, res.text) == ("groq", "groq ok")
    assert llm_mock.calls == ["groq"]

    llm.cache_clear()
    llm_mock.calls.clear()
    llm_mock.behaviour["groq"] = rate_limit_error()
    res2 = llm.chat(MSG)
    assert res2.tier == "gemini"
    assert llm_mock.calls == ["groq", "gemini"]

    llm.cache_clear()
    llm_mock.calls.clear()
    llm_mock.behaviour["gemini"] = timeout_error()
    res3 = llm.chat(MSG)
    assert res3.tier == "local"
    assert llm_mock.calls == ["groq", "gemini", "local"]


def test_privacy_mode_forces_local_only(llm_mock, monkeypatch):
    monkeypatch.setenv("PRIVACY_MODE", "true")
    res = llm.chat(MSG)
    assert res.tier == "local"
    assert llm_mock.calls == ["local"]


def test_missing_keys_and_all_tiers_failed(llm_mock, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY")
    monkeypatch.delenv("GEMINI_API_KEY")
    llm_mock.behaviour["local"] = timeout_error()
    with pytest.raises(llm.AllTiersFailed) as exc:
        llm.chat(MSG)
    assert "groq: no GROQ_API_KEY" in str(exc.value)
    assert "gemini: no GEMINI_API_KEY" in str(exc.value)


def test_ttl_cache_reuses_identical_prompt(llm_mock):
    first = llm.chat(MSG)
    second = llm.chat(MSG)
    assert first.text == second.text
    assert llm_mock.calls == ["groq"]


def test_mock_mode_makes_zero_provider_calls(llm_mock, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "1")
    res = llm.chat(MSG)
    assert res.tier == "mock"
    assert res.text.startswith("[mock]")
    assert llm_mock.calls == []
