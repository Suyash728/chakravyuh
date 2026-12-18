"""Tests for SSRF URL guard, RSS fallback, Semaphore(1) concurrency, and Playwright runner."""

from __future__ import annotations

import asyncio
import socket
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services import browser_runner
from app.services.probes import run_all_probes
from app.services.url_guard import SSRFBlockedError, validate_audit_url

SANDBOX_BASE = "http://127.0.0.1:3000"


@pytest.mark.parametrize(
    "bad_url",
    [
        "http://169.254.169.254/latest/meta-data",
        "file:///etc/passwd",
        "http://127.0.0.1:8787/secret",
        "http://10.0.0.5/internal",
        "http://192.168.1.1/admin",
        "http://localhost:3000/admin",
    ],
)
def test_validate_audit_url_blocks_ssrf_targets(bad_url):
    with pytest.raises(SSRFBlockedError):
        validate_audit_url(bad_url, SANDBOX_BASE)


def test_validate_audit_url_allows_sandbox_and_public_https(monkeypatch):
    sandbox_url = "http://127.0.0.1:3000/sandbox/deceptive"
    assert validate_audit_url(sandbox_url, SANDBOX_BASE) == sandbox_url

    monkeypatch.setattr(
        socket,
        "getaddrinfo",
        lambda host, port: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 0))],
    )
    assert validate_audit_url("https://example.com/checkout", SANDBOX_BASE) == (
        "https://example.com/checkout"
    )


@pytest.mark.asyncio
async def test_rss_exceeded_falls_back_to_cached_verified_replay(monkeypatch):
    monkeypatch.setenv("MAX_RSS_MB", "430")
    monkeypatch.setattr(browser_runner, "current_rss_mb", lambda: 450.0)

    steps, mode = await browser_runner.run_checkout_funnel(
        "http://127.0.0.1:3000/sandbox/deceptive",
        "deceptive",
        "run-rss-1",
        SANDBOX_BASE,
    )
    assert mode == "cached_verified_replay"
    assert len(steps) == 3
    findings = run_all_probes(steps)
    assert len(findings) == 4

    compliant_steps, compliant_mode = await browser_runner.run_checkout_funnel(
        "http://127.0.0.1:3000/sandbox/compliant",
        "compliant",
        "run-rss-2",
        SANDBOX_BASE,
    )
    assert compliant_mode == "cached_verified_replay"
    assert run_all_probes(compliant_steps) == []


@pytest.mark.asyncio
async def test_browser_unavailable_falls_back_and_closes_cleanly(monkeypatch, tmp_path):
    monkeypatch.setattr(browser_runner, "ARTIFACTS_DIR", tmp_path)
    monkeypatch.setattr(browser_runner, "current_rss_mb", lambda: 120.0)

    closed = {"context": False, "browser": False}

    class FakeContext:
        async def route(self, pattern, handler):
            return None

        async def new_page(self):
            raise RuntimeError("page timeout")

        async def close(self):
            closed["context"] = True

    class FakeBrowser:
        async def new_context(self, **kwargs):
            return FakeContext()

        async def close(self):
            closed["browser"] = True

    class FakePlaywrightCM:
        async def __aenter__(self):
            async def launch(**kwargs):
                return FakeBrowser()

            return SimpleNamespace(chromium=SimpleNamespace(launch=launch))

        async def __aexit__(self, *args):
            return False

    monkeypatch.setattr(browser_runner, "async_playwright", lambda: FakePlaywrightCM())

    steps, mode = await browser_runner.run_checkout_funnel(
        "http://127.0.0.1:3000/sandbox/deceptive",
        "deceptive",
        "run-cleanup-1",
        SANDBOX_BASE,
    )
    assert mode == "cached_verified_replay"
    assert len(steps) == 3
    assert closed["context"] is True
    assert closed["browser"] is True


@pytest.mark.asyncio
async def test_live_mocked_playwright_traversal_respects_semaphore_and_cdp(monkeypatch, tmp_path):
    monkeypatch.setattr(browser_runner, "ARTIFACTS_DIR", tmp_path)
    monkeypatch.setattr(browser_runner, "current_rss_mb", lambda: 120.0)
    monkeypatch.setenv("PLAYWRIGHT_WS_ENDPOINT", "ws://127.0.0.1:9222/devtools/browser/1")
    assert isinstance(browser_runner.BROWSER_SEMAPHORE, asyncio.Semaphore)

    async def fake_walk(page, url: str, run_dir: Path):
        return browser_runner.cached_sandbox_steps("compliant", url)

    class FakeContext:
        async def route(self, pattern, handler):
            return None

        async def new_page(self):
            return SimpleNamespace()

        async def close(self):
            return None

    class FakeBrowser:
        async def new_context(self, **kwargs):
            return FakeContext()

        async def close(self):
            return None

    class FakePlaywrightCM:
        async def __aenter__(self):
            async def connect_over_cdp(endpoint: str):
                assert endpoint.startswith("ws://")
                return FakeBrowser()

            return SimpleNamespace(chromium=SimpleNamespace(connect_over_cdp=connect_over_cdp))

        async def __aexit__(self, *args):
            return False

    monkeypatch.setattr(browser_runner, "async_playwright", lambda: FakePlaywrightCM())
    monkeypatch.setattr(browser_runner, "_walk_live_pages", fake_walk)

    steps, mode = await browser_runner.run_checkout_funnel(
        "http://127.0.0.1:3000/sandbox/compliant",
        "compliant",
        "run-cdp-1",
        SANDBOX_BASE,
    )
    assert mode == "cdp"
    assert len(steps) == 3
