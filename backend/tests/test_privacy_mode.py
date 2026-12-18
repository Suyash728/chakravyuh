"""Tests enforcing zero-cloud-byte local model routing in Staging Privacy Mode."""

from __future__ import annotations

import time
from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError

from app.services import browser_runner, llm


def test_privacy_mode_hard_refuses_cloud_even_when_local_fails(monkeypatch):
    monkeypatch.delenv("LLM_MOCK", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")
    monkeypatch.setenv("GEMINI_API_KEY", "fake-gemini-key")
    llm.cache_clear()

    attempted_urls: list[str] = []

    class FailingClient:
        def __init__(self, base_url: str):
            self.base_url = base_url
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

        def _create(self, **kwargs):
            attempted_urls.append(self.base_url)
            req = httpx.Request("POST", f"{self.base_url}/chat/completions")
            raise APIConnectionError(message="vLLM offline", request=req)

    monkeypatch.setattr(llm, "_client", lambda base_url, key, timeout: FailingClient(base_url))

    with pytest.raises(llm.AllTiersFailed) as exc_info:
        llm.chat(
            [{"role": "user", "content": "Map CCPA clause"}],
            privacy_mode=True,
            tiers=("groq", "gemini", "local"),
        )

    assert "local" in str(exc_info.value)
    assert all("groq.com" not in u and "googleapis.com" not in u for u in attempted_urls)


def test_privacy_mode_reports_zero_external_bytes_vs_cloud_bytes(monkeypatch):
    monkeypatch.delenv("LLM_MOCK", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "fake-groq-key")
    llm.cache_clear()

    class SuccessClient:
        def __init__(self, base_url: str):
            self.base_url = base_url
            self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

        def _create(self, **kwargs):
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(message=SimpleNamespace(content='{"clause_id":"CCPA-02"}'))
                ]
            )

    monkeypatch.setattr(llm, "_client", lambda base_url, key, timeout: SuccessClient(base_url))

    local_res = llm.chat([{"role": "user", "content": "Audit step 2"}], privacy_mode=True)
    assert local_res.tier == "local"
    assert local_res.external_bytes_sent == 0

    cloud_res = llm.chat(
        [{"role": "user", "content": "Audit step 2"}],
        privacy_mode=False,
        tiers=("groq",),
    )
    assert cloud_res.tier == "groq"
    assert cloud_res.external_bytes_sent > 0


def test_privacy_mode_audit_run_records_zero_external_bytes_in_dossier(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.setattr(browser_runner, "current_rss_mb", lambda: 999.0)

    start = client.post("/api/runs", json={"preset": "deceptive", "privacy_mode": True})
    assert start.status_code == 200
    run_id = start.json()["data"]["run_id"]

    deadline = time.monotonic() + 5.0
    data = {}
    while time.monotonic() < deadline:
        res = client.get(f"/api/runs/{run_id}")
        data = res.json()["data"]
        if data["status"] == "completed":
            break
        time.sleep(0.02)

    assert data["status"] == "completed"
    assert data["external_bytes_sent"] == 0

    dossier_res = client.get(f"/api/runs/{run_id}/dossier")
    assert dossier_res.status_code == 200
    assert dossier_res.json()["data"]["external_bytes_sent"] == 0
