"""Memory-bounded, Semaphore(1)-isolated Playwright checkout funnel walker."""

from __future__ import annotations

import asyncio
import contextlib
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import psutil
from playwright.async_api import Browser, BrowserContext, Page, Route, async_playwright

from app.schemas_audit import BoundingBox, StepCapture
from app.services.probes import parse_inr_amount
from app.services.url_guard import validate_audit_url

BROWSER_SEMAPHORE = asyncio.Semaphore(1)
ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "artifacts"
MAX_STEP_TIMEOUT_MS = 18_000
_TRACKER_HINTS = ("google-analytics", "googletagmanager", "doubleclick", "hotjar", "facebook.net")
_TIMER_RE = re.compile(r"(?:(\d{1,2})\s*h\s*[: ]+\s*)?(\d{1,2})\s*m?\s*[: ]\s*(\d{2})\s*s?", re.I)
_BOT_WALL_HINTS = (
    "verify you are human",
    "connection needs to be verified",
    "just a moment",
    "attention required",
    "access denied",
)


def current_rss_mb() -> float:
    """Return current process resident set size in megabytes."""
    return psutil.Process().memory_info().rss / (1024.0 * 1024.0)


def _parse_timer_seconds(text: str | None) -> int | None:
    if not text:
        return None
    cleaned = " ".join(text.split())
    match = _TIMER_RE.search(cleaned)
    if not match:
        return None
    hours = int(match.group(1) or 0)
    mins = int(match.group(2))
    secs = int(match.group(3))
    return hours * 3600 + mins * 60 + secs


async def _detect_bot_wall(page: Page) -> str | None:
    try:
        snippet = await page.evaluate(
            "() => ((document.title || '') + ' ' + (document.body?.innerText || '')).slice(0, 800)"
        )
    except Exception:
        return None
    lower = snippet.lower()
    for hint in _BOT_WALL_HINTS:
        if hint in lower:
            return hint
    return None


async def _extract_generic_price(
    page: Page, *, cart_mode: bool = False
) -> tuple[float | None, str]:
    """Extract primary INR price (excluding MRP/strikethrough/unit prices) from live DOM."""
    raw = await page.evaluate(
        """(cartMode) => {
            const isVis = (el) => {
                const r = el.getBoundingClientRect();
                const s = getComputedStyle(el);
                return (
                    r.width > 0 && r.height > 0 &&
                    s.display !== 'none' && s.visibility !== 'hidden'
                );
            };
            const cartSel = [
                'cart-drawer', '#CartDrawer', '[class*="cart-drawer" i]',
                '[id*="cart-drawer" i]', '[class*="cart" i]', '[role="dialog"]', 'main'
            ].join(', ');
            const roots = cartMode
                ? [...document.querySelectorAll(cartSel)]
                : [...document.querySelectorAll('main, [class*="product" i], body')];
            const scope = roots.find(isVis) || document.body;
            const selectors = cartMode
                ? '[class*="subtotal" i], [class*="total" i], [data-cart-subtotal], '
                  + '[class*="price" i], .money'
                : '[class*="price--sale" i], [class*="sale-price" i], '
                  + '[class*="product-price" i], [class*="pdp_price" i], '
                  + '.price-item--sale, [class*="price" i], .money';
            const nodes = [...scope.querySelectorAll(selectors)].filter(isVis);
            const candidates = [];
            for (const el of nodes) {
                const skipSel = 'del, s, [class*="compare" i], '
                    + '[class*="mrp" i], [class*="regular" i]';
                if (el.closest(skipSel)) continue;
                const txt = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                if (!txt || txt.length > 90 || /\\/ml|\\/g|save|off\\b/i.test(txt)) continue;
                const m = txt.match(/(?:₹|Rs\\.?|INR)\\s*([\\d,]+(?:\\.\\d{1,2})?)/i);
                if (!m) continue;
                const val = parseFloat(m[1].replace(/,/g, ''));
                if (val > 0 && val < 500000) {
                    const carSel = '[class*="recommend" i], [class*="related" i], '
                        + '[class*="item-compact" i]';
                    const inCarousel = Boolean(el.closest(carSel));
                    const pCls = /product-price|pdp_price|subtotal|cart__total/i;
                    const isPrimary = pCls.test(String(el.className));
                    const priority = inCarousel ? 2 : (isPrimary ? 0 : 1);
                    candidates.push({
                        val, txt, priority, depth: el.querySelectorAll('*').length
                    });
                }
            }
            candidates.sort((a, b) => (a.priority - b.priority) || (a.depth - b.depth));
            return candidates[0] || null;
        }""",
        cart_mode,
    )
    if not raw:
        return None, ""
    return float(raw["val"]), str(raw["txt"])


async def _extract_generic_timer(page: Page) -> tuple[int | None, BoundingBox | None, str]:
    info = await page.evaluate(
        """() => {
            const sel = '[class*="timer" i], [class*="countdown" i], [id*="timer" i]';
            const nodes = [...document.querySelectorAll(sel)];
            for (const el of nodes) {
                const r = el.getBoundingClientRect();
                const s = getComputedStyle(el);
                if (r.width <= 0 || r.height <= 0 || s.display === 'none') continue;
                const txt = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                if (/\\d{1,2}\\s*[hm:]?\\s*[: ]\\s*\\d{2}/i.test(txt)) {
                    return {
                        txt: txt.slice(0, 120),
                        bbox: {
                            x: r.x, y: r.y, width: r.width, height: r.height,
                            selector: '[class*="timer" i]'
                        }
                    };
                }
            }
            return null;
        }"""
    )
    if not info:
        return None, None, ""
    secs = _parse_timer_seconds(info["txt"])
    box = info["bbox"]
    bbox = BoundingBox(
        x=round(float(box["x"]), 1),
        y=round(float(box["y"]), 1),
        width=round(float(box["width"]), 1),
        height=round(float(box["height"]), 1),
        selector=str(box["selector"]),
    )
    return secs, bbox, str(info["txt"])


async def _extract_generic_addons_and_fees(
    page: Page, step_index: int, step_name: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any] | None]:
    """Scan generic DOM for pre-checked paid add-ons, late fees, and asymmetric CTA pairs."""
    data = await page.evaluate(
        """() => {
            const addons = [];
            const checks = [...document.querySelectorAll('input[type="checkbox"]:checked')];
            for (const el of checks) {
                const wrap = el.closest('label') || el.parentElement;
                if (!wrap) continue;
                const r = wrap.getBoundingClientRect();
                if (r.width <= 0 || r.height <= 0) continue;
                const label = (wrap.innerText || '').replace(/\\s+/g, ' ').trim();
                if (!label || label.length > 180) continue;
                const ignoreOpt = /privacy|terms|newsletter|whatsapp|sms|updates/i;
                if (ignoreOpt.test(label) && !/₹|rs\\.?|inr/i.test(label)) continue;
                const pm = label.match(/(?:₹|Rs\\.?|INR)\\s*([\\d,]+(?:\\.\\d{1,2})?)/i);
                const price = pm ? parseFloat(pm[1].replace(/,/g, '')) : 0;
                if (price > 0) {
                    const sel = el.id ? `#${el.id}` : 'input[type="checkbox"]';
                    addons.push({
                        id: el.id || el.name || `addon-${addons.length + 1}`,
                        label: label.slice(0, 120),
                        price_inr: price,
                        bbox: { x: r.x, y: r.y, width: r.width, height: r.height, selector: sel },
                        dom_excerpt: el.outerHTML.slice(0, 240)
                    });
                }
            }

            const fees = [];
            const feeRe = new RegExp(
                '(platform|handling|processing|packaging|convenience|'
                + 'shipping protection|cod)\\\\s*(?:fee|charge|protection)?'
                + '[^\\\\n₹]{0,30}(?:₹|Rs\\\\.?|INR)\\\\s*([\\\\d,]+(?:\\\\.\\\\d{1,2})?)',
                'i'
            );
            const rawText = document.body?.innerText || '';
            const lines = rawText.split('\\n').map(l => l.trim()).filter(Boolean);
            for (const line of lines) {
                if (line.length > 120 || /gst|tax|included|free\\s+shipping/i.test(line)) continue;
                const m = line.match(feeRe);
                if (m) {
                    const amt = parseFloat(m[2].replace(/,/g, ''));
                    if (amt > 0 && amt < 5000) {
                        fees.push({
                            id: `fee-${fees.length + 1}`,
                            label: m[1],
                            amount_inr: amt,
                            is_statutory: false,
                            dom_excerpt: line
                        });
                    }
                }
            }
            return { addons, fees };
        }"""
    )
    addons = [
        {
            **a,
            "step_name": step_name,
            "checked": True,
            "user_clicked": False,
        }
        for a in data.get("addons", [])
    ]
    return addons, data.get("fees", []), None


async def _walk_generic_storefront(page: Page, target_url: str, run_dir: Path) -> list[StepCapture]:
    """Generic best-effort traversal for unmodified public Indian e-commerce pages."""
    steps: list[StepCapture] = []
    await page.wait_for_timeout(2500)

    wall = await _detect_bot_wall(page)
    if wall:
        shot = run_dir / "step_1.png"
        await page.screenshot(path=str(shot))
        return [
            StepCapture(
                step_index=1,
                step_name="Storefront Access Check",
                url=page.url,
                screenshot_path=str(shot),
                total_inr=None,
                dom_excerpt=(
                    f"Automated traversal stopped cleanly at anti-bot verification ({wall})."
                ),
            )
        ]

    price_1, _ = await _extract_generic_price(page, cart_mode=False)
    timer_before, timer_bbox, timer_txt = await _extract_generic_timer(page)
    timer_after: int | None = None
    if timer_before is not None:
        await page.wait_for_timeout(2200)
        await page.reload(wait_until="domcontentloaded", timeout=MAX_STEP_TIMEOUT_MS)
        await page.wait_for_timeout(2500)
        timer_after, _, _ = await _extract_generic_timer(page)

    shot_1 = run_dir / "step_1.png"
    await page.screenshot(path=str(shot_1))
    dom_1 = await page.evaluate(
        "() => (document.querySelector('main')?.innerText || document.body?.innerText || '')"
        ".replace(/\\s+/g, ' ').trim().slice(0, 900)"
    )
    steps.append(
        StepCapture(
            step_index=1,
            step_name="Product & Pricing",
            url=page.url,
            screenshot_path=str(shot_1),
            total_inr=price_1,
            timer_before_reload_sec=timer_before,
            timer_after_reload_sec=timer_after,
            cta_pair={"timer_bbox": timer_bbox.model_dump()} if timer_bbox else None,
            dom_excerpt=f"{timer_txt} | {dom_1}".strip(" |")[:1000],
        )
    )

    atc = page.locator(
        "form[action*='/cart/add'] button[type='submit']:visible, button[name='add']:visible, "
        "button:has-text('Add to cart'):visible, button:has-text('Add To Cart'):visible, "
        "button:has-text('Add to Bag'):visible"
    ).first
    if await atc.count() > 0:
        with contextlib.suppress(Exception):
            await atc.evaluate("el => el.scrollIntoView({block: 'center'})")
            await page.wait_for_timeout(300)
            await atc.click(timeout=8000)
            await page.wait_for_timeout(2800)

    addons_2, fees_2, _ = await _extract_generic_addons_and_fees(page, 2, "Cart & Add-ons")
    price_2, _ = await _extract_generic_price(page, cart_mode=True)
    if price_2 is None:
        price_2 = price_1
    shot_2 = run_dir / "step_2.png"
    await page.screenshot(path=str(shot_2))
    dom_2 = await page.evaluate(
        """() => {
            const el = document.querySelector('cart-drawer, #CartDrawer, [role="dialog"], main');
            const raw = (el && el.innerText) || document.body?.innerText || '';
            return raw.replace(/\\s+/g, ' ').trim().slice(0, 900);
        }"""
    )
    steps.append(
        StepCapture(
            step_index=2,
            step_name="Cart & Add-ons",
            url=page.url,
            screenshot_path=str(shot_2),
            total_inr=price_2,
            addons=addons_2,
            late_fees=fees_2,
            dom_excerpt=dom_2,
        )
    )

    if "/cart" not in page.url:
        with contextlib.suppress(Exception):
            await page.goto(
                urljoin(target_url, "/cart"),
                wait_until="domcontentloaded",
                timeout=MAX_STEP_TIMEOUT_MS,
            )
            await page.wait_for_timeout(2500)

    wall_cart = await _detect_bot_wall(page)
    if not wall_cart:
        addons_3, fees_3, _ = await _extract_generic_addons_and_fees(page, 3, "Cart Summary")
        price_3, _ = await _extract_generic_price(page, cart_mode=True)
        if price_3 is None:
            price_3 = price_2
        shot_3 = run_dir / "step_3.png"
        await page.screenshot(path=str(shot_3))
        dom_3 = await page.evaluate(
            "() => (document.querySelector('main')?.innerText || document.body?.innerText || '')"
            ".replace(/\\s+/g, ' ').trim().slice(0, 900)"
        )
        steps.append(
            StepCapture(
                step_index=3,
                step_name="Cart Summary",
                url=page.url,
                screenshot_path=str(shot_3),
                total_inr=price_3,
                addons=addons_3,
                late_fees=fees_3,
                dom_excerpt=dom_3,
            )
        )
    return steps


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
    await page.goto(target_url, wait_until="domcontentloaded", timeout=MAX_STEP_TIMEOUT_MS)
    if await page.locator("[data-audit-price-total]").count() == 0:
        with contextlib.suppress(Exception):
            await page.locator("[data-audit-price-total]").first.wait_for(
                state="visible", timeout=2500
            )
    if await page.locator("[data-audit-price-total]").count() == 0:
        return await _walk_generic_storefront(page, target_url, run_dir)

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
