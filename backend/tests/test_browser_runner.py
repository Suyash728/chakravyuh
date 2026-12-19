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
    assert len(steps) == 4
    findings = run_all_probes(steps)
    assert len(findings) == 5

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
    assert len(steps) == 4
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
    assert len(steps) == 4


@pytest.mark.asyncio
async def test_generic_storefront_traversal_and_bot_wall_guard(tmp_path):
    class FakeGenericPage:
        def __init__(self, wall: str | None = None):
            self.url = "https://shop.example.in/products/cleanser"
            self.wall = wall

        def locator(self, _selector: str):
            class _Empty:
                first = None

                async def count(self):
                    return 0

            e = _Empty()
            e.first = e
            return e

        async def wait_for_timeout(self, _ms: int):
            return None

        async def screenshot(self, path: str):
            Path(path).write_bytes(b"png")

        async def reload(self, **_kwargs):
            return None

        async def goto(self, url: str, **_kwargs):
            self.url = url

        async def evaluate(self, script: str, arg=None):
            if "document.title" in script:
                return self.wall or "cleanser ₹269"
            if "cartMode" in script:
                return {"val": 269.0, "txt": "₹269"}
            if "countdown" in script:
                return None
            if 'input[type="checkbox"]:checked' in script:
                return {
                    "addons": [
                        {
                            "id": "bag-protect",
                            "label": "Bag Protection ₹49",
                            "price_inr": 49.0,
                            "bbox": {
                                "x": 10,
                                "y": 10,
                                "width": 100,
                                "height": 20,
                                "selector": "#bag-protect",
                            },
                            "dom_excerpt": '<input id="bag-protect" checked />',
                        }
                    ],
                    "fees": [],
                }
            return "Sample Store ₹269"

    wall_steps = await browser_runner._walk_generic_storefront(
        FakeGenericPage(wall="Verify you are human"),
        "https://shop.example.in/products/cleanser",
        tmp_path,
    )
    assert len(wall_steps) == 1
    assert "anti-bot verification" in wall_steps[0].dom_excerpt

    ok_steps = await browser_runner._walk_generic_storefront(
        FakeGenericPage(wall=None),
        "https://shop.example.in/products/cleanser",
        tmp_path,
    )
    assert len(ok_steps) == 3
    assert ok_steps[0].total_inr == 269.0
    findings = run_all_probes(ok_steps)
    assert any(f.default_ccpa_clause_id == "CCPA-02" for f in findings)
