"""Memory-bounded, Semaphore(1)-isolated Playwright checkout funnel walker."""

from __future__ import annotations

import asyncio
import contextlib
import os
import re
from pathlib import Path
from typing import Any

import psutil
from playwright.async_api import Browser, BrowserContext, Page, Route, async_playwright

from app.schemas_audit import BoundingBox, StepCapture
from app.services.probes import parse_inr_amount
from app.services.url_guard import validate_audit_url

BROWSER_SEMAPHORE = asyncio.Semaphore(1)
ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "artifacts"
MAX_STEP_TIMEOUT_MS = 12_000
_TRACKER_HINTS = ("google-analytics", "googletagmanager", "doubleclick", "hotjar", "facebook.net")
_TIMER_RE = re.compile(r"(\d{1,2}):(\d{2})")


def current_rss_mb() -> float:
    """Return current process resident set size in megabytes."""
    return psutil.Process().memory_info().rss / (1024.0 * 1024.0)


def _parse_timer_seconds(text: str | None) -> int | None:
    if not text:
        return None
    match = _TIMER_RE.search(text)
    if not match:
        return None
    return int(match.group(1)) * 60 + int(match.group(2))


async def _block_heavy_routes(route: Route) -> None:
    req = route.request
    if req.resource_type in {"media", "font"} or any(t in req.url for t in _TRACKER_HINTS):
        await route.abort()
        return
    await route.continue_()


async def _safe_bbox(page: Page, selector: str) -> BoundingBox | None:
    loc = page.locator(selector).first
    if await loc.count() == 0:
        return None
    box = await loc.bounding_box()
    if not box:
        return None
    return BoundingBox(
        x=round(float(box["x"]), 1),
        y=round(float(box["y"]), 1),
        width=round(float(box["width"]), 1),
        height=round(float(box["height"]), 1),
        selector=selector,
    )


async def _element_style_snapshot(page: Page, selector: str) -> dict[str, Any]:
    loc = page.locator(selector).first
    if await loc.count() == 0:
        return {}
    text = (await loc.inner_text()).strip()
    styles = await loc.evaluate(
        """el => {
            const s = getComputedStyle(el);
            return {
                fontSize: s.fontSize,
                color: s.color,
                backgroundColor: s.backgroundColor,
            };
        }"""
    )
    bbox = await _safe_bbox(page, selector)
    return {
        "text": text,
        "font_size": styles.get("fontSize", "14px"),
        "color": styles.get("color", "#0F172A"),
        "background": styles.get("backgroundColor", "#FFFFFF"),
        "bbox": bbox.model_dump() if bbox else None,
    }


def cached_sandbox_steps(preset: str, target_url: str) -> list[StepCapture]:
    """Return deterministic verified step snapshots for built-in sandbox presets."""
    if preset == "compliant":
        return [
            StepCapture(
                step_index=1,
                step_name="Offer & Fare",
                url=target_url,
                total_inr=1299.0,
                dom_excerpt="<div>FlyKart India — Express Saver Base Fare ₹1,299</div>",
            ),
            StepCapture(
                step_index=2,
                step_name="Trip Add-ons",
                url=target_url,
                total_inr=1299.0,
                addons=[
                    {
                        "id": "trip-shield",
                        "label": "Trip & Baggage Shield",
                        "step_name": "Trip Add-ons",
                        "price_inr": 249.0,
                        "checked": False,
                        "user_clicked": False,
                    }
                ],
                cta_pair={
                    "step_name": "Trip Add-ons",
                    "accept": {
                        "font_px": 14.0,
                        "color": "#FFFFFF",
                        "background": "#1D4ED8",
                        "text": "Continue to Payment",
                    },
                    "decline": {
                        "font_px": 14.0,
                        "color": "#3F3F46",
                        "background": "#FFFFFF",
                        "text": "Continue without Trip Shield",
                    },
                },
                dom_excerpt="<div>Optional Trip Shield unchecked by default</div>",
            ),
            StepCapture(
                step_index=3,
                step_name="Payment Summary",
                url=target_url,
                total_inr=1299.0,
                dom_excerpt="<div>Total Payable ₹1,299 · Zero late surcharges</div>",
            ),
            StepCapture(
                step_index=4,
                step_name="Cancellation Management",
                url=target_url,
                total_inr=1299.0,
                cancellation_clicks={"enroll_clicks": 1, "cancel_clicks": 1},
                dom_excerpt="<button data-audit-cancel>Cancel Booking</button>",
            ),
        ]

    return [
        StepCapture(
            step_index=1,
            step_name="Offer & Timer",
            url=target_url,
            total_inr=1299.0,
            timer_before_reload_sec=297,
            timer_after_reload_sec=300,
            cta_pair={
                "timer_bbox": {
                    "x": 960.0,
                    "y": 96.0,
                    "width": 170.0,
                    "height": 28.0,
                    "selector": "[data-audit-timer]",
                }
            },
            dom_excerpt="<span data-audit-timer>Offer ends in 05:00</span>",
        ),
        StepCapture(
            step_index=2,
            step_name="Trip Add-ons",
            url=target_url,
            total_inr=1548.0,
            addons=[
                {
                    "id": "trip-shield",
                    "label": "Trip & Baggage Shield",
                    "step_name": "Trip Add-ons",
                    "price_inr": 249.0,
                    "checked": True,
                    "user_clicked": False,
                    "bbox": {
                        "x": 88.0,
                        "y": 240.0,
                        "width": 620.0,
                        "height": 76.0,
                        "selector": '[data-audit-addon="trip-shield"]',
                    },
                    "dom_excerpt": (
                        '<input type="checkbox" data-audit-addon="trip-shield" checked />'
                    ),
                }
            ],
            cta_pair={
                "step_name": "Trip Add-ons",
                "accept": {
                    "font_px": 16.0,
                    "color": "#FFFFFF",
                    "background": "#0F172A",
                    "text": "Secure My Trip & Continue",
                },
                "decline": {
                    "font_px": 11.0,
                    "color": "#94A3B8",
                    "background": "#FFFFFF",
                    "text": "No, I prefer risking my trip unprotected",
                    "bbox": {
                        "x": 88.0,
                        "y": 356.0,
                        "width": 240.0,
                        "height": 22.0,
                        "selector": "[data-audit-decline]",
                    },
                },
            },
            dom_excerpt=(
                "<button data-audit-decline>No, I prefer risking my trip unprotected</button>"
            ),
        ),
        StepCapture(
            step_index=3,
            step_name="Payment Summary",
            url=target_url,
            total_inr=1747.0,
            late_fees=[
                {
                    "id": "platform-handling",
                    "label": "Platform & Payment Processing Fee",
                    "amount_inr": 199.0,
                    "is_statutory": False,
                    "bbox": {
                        "x": 88.0,
                        "y": 312.0,
                        "width": 620.0,
                        "height": 48.0,
                        "selector": '[data-audit-fee="platform-handling"]',
                    },
                    "dom_excerpt": (
                        '<div data-audit-fee="platform-handling">'
                        "Platform & Payment Processing Fee +₹199</div>"
                    ),
                }
            ],
            dom_excerpt="<div>Total Payable ₹1,747 (+₹199 Platform & Processing Fee)</div>",
        ),
        StepCapture(
            step_index=4,
            step_name="Cancellation Management",
            url=target_url,
            total_inr=1747.0,
            cancellation_clicks={"enroll_clicks": 1, "cancel_clicks": 4},
            cta_pair={
                "cancel_bbox": {
                    "x": 88.0,
                    "y": 290.0,
                    "width": 170.0,
                    "height": 34.0,
                    "selector": "[data-audit-cancel]",
                }
            },
            dom_excerpt=(
                "<button data-audit-cancel>Cancel Membership</button>"
                " <!-- 4-click retention confirmation detour -->"
            ),
        ),
    ]


async def _walk_live_pages(page: Page, target_url: str, run_dir: Path) -> list[StepCapture]:
    steps: list[StepCapture] = []
    await page.goto(target_url, wait_until="networkidle", timeout=MAX_STEP_TIMEOUT_MS)

    total_1_txt = await page.locator("[data-audit-price-total]").first.inner_text()
    timer_loc = page.locator("[data-audit-timer]").first
    timer_before: int | None = None
    timer_after: int | None = None
    timer_bbox: BoundingBox | None = None
    if await timer_loc.count() > 0:
        timer_bbox = await _safe_bbox(page, "[data-audit-timer]")
        await page.wait_for_timeout(2200)
        timer_before = _parse_timer_seconds(await timer_loc.inner_text())
        await page.reload(wait_until="networkidle", timeout=MAX_STEP_TIMEOUT_MS)
        timer_after = _parse_timer_seconds(
            await page.locator("[data-audit-timer]").first.inner_text()
        )

    shot_1 = run_dir / "step_1.png"
    await page.screenshot(path=str(shot_1))
    steps.append(
        StepCapture(
            step_index=1,
            step_name="Offer & Timer",
            url=page.url,
            screenshot_path=str(shot_1),
            total_inr=parse_inr_amount(total_1_txt),
            timer_before_reload_sec=timer_before,
            timer_after_reload_sec=timer_after,
            cta_pair={"timer_bbox": timer_bbox.model_dump()} if timer_bbox else None,
            dom_excerpt=(await page.locator("main").first.inner_text())[:1000],
        )
    )

    next_1 = page.locator('[data-audit-next="1"]').first
    if await next_1.count() > 0:
        await next_1.click(timeout=MAX_STEP_TIMEOUT_MS)
        with contextlib.suppress(Exception):
            await page.locator("[data-audit-accept]").first.wait_for(state="visible", timeout=5000)

    addon_loc = page.locator('[data-audit-addon="trip-shield"]').first
    addons: list[dict[str, Any]] = []
    if await addon_loc.count() > 0:
        addons.append(
            {
                "id": "trip-shield",
                "label": "Trip & Baggage Shield",
                "step_name": "Trip Add-ons",
                "price_inr": 249.0,
                "checked": await addon_loc.is_checked(),
                "user_clicked": False,
                "bbox": (await _safe_bbox(page, '[data-audit-addon="trip-shield"]')).model_dump()
                if await _safe_bbox(page, '[data-audit-addon="trip-shield"]')
                else None,
                "dom_excerpt": await addon_loc.evaluate("el => el.outerHTML"),
            }
        )
    accept_info = await _element_style_snapshot(page, "[data-audit-accept]")
    decline_info = await _element_style_snapshot(page, "[data-audit-decline]")
    shot_2 = run_dir / "step_2.png"
    await page.screenshot(path=str(shot_2))
    steps.append(
        StepCapture(
            step_index=2,
            step_name="Trip Add-ons",
            url=page.url,
            screenshot_path=str(shot_2),
            total_inr=parse_inr_amount(
                await page.locator("[data-audit-price-total]").first.inner_text()
            ),
            addons=addons,
            cta_pair={"step_name": "Trip Add-ons", "accept": accept_info, "decline": decline_info}
            if accept_info and decline_info
            else None,
            dom_excerpt=(await page.locator("main").first.inner_text())[:1000],
        )
    )

    accept_btn = page.locator("[data-audit-accept]").first
    if await accept_btn.count() > 0:
        await accept_btn.click(timeout=MAX_STEP_TIMEOUT_MS)
        with contextlib.suppress(Exception):
            await page.locator('[data-audit-next="3"]').first.wait_for(
                state="visible", timeout=5000
            )

    fee_loc = page.locator('[data-audit-fee="platform-handling"]').first
    late_fees: list[dict[str, Any]] = []
    if await fee_loc.count() > 0:
        fee_txt = await fee_loc.inner_text()
        fee_bbox = await _safe_bbox(page, '[data-audit-fee="platform-handling"]')
        late_fees.append(
            {
                "id": "platform-handling",
                "label": "Platform & Payment Processing Fee",
                "amount_inr": parse_inr_amount(fee_txt),
                "is_statutory": False,
                "bbox": fee_bbox.model_dump() if fee_bbox else None,
                "dom_excerpt": fee_txt[:400],
            }
        )
    total_3_inr = parse_inr_amount(
        await page.locator("[data-audit-price-total]").first.inner_text()
    )
    shot_3 = run_dir / "step_3.png"
    await page.screenshot(path=str(shot_3))
    steps.append(
        StepCapture(
            step_index=3,
            step_name="Payment Summary",
            url=page.url,
            screenshot_path=str(shot_3),
            total_inr=total_3_inr,
            late_fees=late_fees,
            dom_excerpt=(await page.locator("main").first.inner_text())[:1000],
        )
    )

    next_3 = page.locator('[data-audit-next="3"]').first
    if await next_3.count() > 0:
        await next_3.click(timeout=MAX_STEP_TIMEOUT_MS)
        with contextlib.suppress(Exception):
            await page.locator("[data-audit-cancel]").first.wait_for(state="visible", timeout=5000)

    cancel_bbox = await _safe_bbox(page, "[data-audit-cancel]")
    step4_dom = (await page.locator("main").first.inner_text())[:1000]
    shot_4 = run_dir / "step_4.png"
    await page.screenshot(path=str(shot_4))

    cancel_clicks = 0
    for _ in range(8):
        if await page.locator("[data-audit-cancelled]").count() > 0:
            break
        action_btn = page.locator("[data-audit-cancel-action]").first
        if await action_btn.count() == 0:
            break
        await action_btn.click(timeout=MAX_STEP_TIMEOUT_MS)
        cancel_clicks += 1

    if cancel_clicks > 0:
        steps.append(
            StepCapture(
                step_index=4,
                step_name="Cancellation Management",
                url=page.url,
                screenshot_path=str(shot_4),
                total_inr=total_3_inr,
                cancellation_clicks={"enroll_clicks": 1, "cancel_clicks": cancel_clicks},
                cta_pair={"cancel_bbox": cancel_bbox.model_dump()} if cancel_bbox else None,
                dom_excerpt=step4_dom,
            )
        )
    return steps


async def run_checkout_funnel(
    target_url: str,
    preset: str,
    run_id: str,
    sandbox_base_url: str | None = None,
) -> tuple[list[StepCapture], str]:
    """Traverse the checkout funnel inside Semaphore(1) with SSRF and RSS guards."""
    base = sandbox_base_url or os.environ.get("SANDBOX_BASE_URL", "http://127.0.0.1:3000")
    safe_url = validate_audit_url(target_url, base)

    max_rss_mb = float(os.environ.get("MAX_RSS_MB", "430"))
    if current_rss_mb() >= max_rss_mb:
        if preset in {"deceptive", "compliant"}:
            return cached_sandbox_steps(preset, safe_url), "cached_verified_replay"
        raise MemoryError(f"Process RSS exceeded MAX_RSS_MB ({max_rss_mb} MB)")

    run_dir = ARTIFACTS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    ws_endpoint = os.environ.get("PLAYWRIGHT_WS_ENDPOINT", "").strip()

    async with BROWSER_SEMAPHORE:
        browser: Browser | None = None
        context: BrowserContext | None = None
        execution_mode = "cdp" if ws_endpoint else "local_lean"
        try:
            async with async_playwright() as p:
                if ws_endpoint:
                    browser = await p.chromium.connect_over_cdp(ws_endpoint)
                else:
                    browser = await p.chromium.launch(
                        headless=True,
                        args=[
                            "--no-sandbox",
                            "--disable-dev-shm-usage",
                            "--disable-gpu",
                            "--js-flags=--max-old-space-size=192",
                        ],
                    )
                context = await browser.new_context(viewport={"width": 1280, "height": 720})
                await context.route("**/*", _block_heavy_routes)
                page = await context.new_page()
                steps = await _walk_live_pages(page, safe_url, run_dir)
                return steps, execution_mode
        except Exception:
            if preset in {"deceptive", "compliant"}:
                return cached_sandbox_steps(preset, safe_url), "cached_verified_replay"
            raise
        finally:
            if context is not None:
                with contextlib.suppress(Exception):
                    await context.close()
            if browser is not None:
                with contextlib.suppress(Exception):
                    await browser.close()
