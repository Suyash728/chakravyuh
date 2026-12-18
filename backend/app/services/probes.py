"""Deterministic CCPA behavioral probes over captured checkout step snapshots.

Pass/fail verdicts in this module are purely mathematical and DOM-driven; no LLM calls
occur here so dark-pattern detection remains 100% reproducible and tamper-resistant.
"""

from __future__ import annotations

import re
from typing import Any

from app.schemas_audit import BoundingBox, ProbeFinding, ProbeType, StepCapture

_AMOUNT_RE = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?")
_RGB_RE = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")
_HEX_RE = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_SHAME_RE = re.compile(
    r"\b(risk(?:ing)?|unprotected|lose\s+protection|miss\s+out|forfeit|prefer\s+paying\s+more)\b",
    re.IGNORECASE,
)


def parse_inr_amount(text: str | None) -> float:
    """Parse an INR currency string (e.g. '₹1,747', 'INR 1299.50') safely to float."""
    if text is None:
        return 0.0
    if isinstance(text, (int, float)):
        return float(text)
    if not isinstance(text, str):
        return 0.0
    cleaned = text.strip()
    if not cleaned:
        return 0.0
    match = _AMOUNT_RE.search(cleaned)
    if not match:
        return 0.0
    try:
        return float(match.group(0).replace(",", ""))
    except ValueError:
        return 0.0


def _coerce_bbox(raw: Any) -> BoundingBox | None:
    if raw is None:
        return None
    if isinstance(raw, BoundingBox):
        return raw
    if isinstance(raw, dict) and raw.get("selector"):
        try:
            return BoundingBox(**raw)
        except Exception:
            return None
    return None


def _truncate_excerpt(text: str | None, limit: int = 1200) -> str:
    if not text:
        return ""
    return text[:limit]


def _parse_color(value: str | None) -> tuple[int, int, int] | None:
    if not value or not isinstance(value, str):
        return None
    s = value.strip()
    hex_match = _HEX_RE.match(s)
    if hex_match:
        h = hex_match.group(1)
        if len(h) == 3:
            h = "".join(ch * 2 for ch in h)
        return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    rgb_match = _RGB_RE.search(s)
    if rgb_match:
        return (
            min(255, int(rgb_match.group(1))),
            min(255, int(rgb_match.group(2))),
            min(255, int(rgb_match.group(3))),
        )
    return None


def _channel_luminance(c: int) -> float:
    srgb = c / 255.0
    return srgb / 12.92 if srgb <= 0.03928 else ((srgb + 0.055) / 1.055) ** 2.4


def _relative_luminance(rgb: tuple[int, int, int]) -> float:
    r, g, b = rgb
    return (
        0.2126 * _channel_luminance(r)
        + 0.7152 * _channel_luminance(g)
        + 0.0722 * _channel_luminance(b)
    )


def _contrast_ratio(fg: tuple[int, int, int], bg: tuple[int, int, int]) -> float:
    l1 = _relative_luminance(fg)
    l2 = _relative_luminance(bg)
    bright, dark = max(l1, l2), min(l1, l2)
    return round((bright + 0.05) / (dark + 0.05), 2)


def _extract_contrast(btn: dict[str, Any]) -> float | None:
    if isinstance(btn.get("contrast"), (int, float)):
        return float(btn["contrast"])
    fg = _parse_color(btn.get("color"))
    bg = _parse_color(btn.get("background"))
    if fg and bg:
        return _contrast_ratio(fg, bg)
    return None


def _extract_font_px(btn: dict[str, Any]) -> float:
    raw = btn.get("font_px") or btn.get("font_size")
    if isinstance(raw, (int, float)):
        return float(raw)
    if isinstance(raw, str):
        parsed = parse_inr_amount(raw)
        if parsed > 0:
            return parsed
    return 0.0


def probe_timer_reload_reset(
    timer_before_reload_sec: int | None,
    timer_after_reload_sec: int | None,
    bbox: BoundingBox | None,
    dom_excerpt: str,
) -> ProbeFinding | None:
    """Flag False Urgency (CCPA-01) when countdown resets or fails to advance on reload."""
    if timer_before_reload_sec is None or timer_after_reload_sec is None:
        return None
    if timer_before_reload_sec < 0 or timer_after_reload_sec < 0:
        return None
    if timer_after_reload_sec < timer_before_reload_sec:
        return None
    return ProbeFinding(
        finding_id="probe-false-urgency-step-1",
        probe_type=ProbeType.FALSE_URGENCY,
        step_index=1,
        step_name="Offer & Timer",
        severity="high",
        title="Countdown timer resets after page reload",
        raw_telemetry={
            "before_sec": timer_before_reload_sec,
            "after_sec": timer_after_reload_sec,
            "reset_detected": True,
        },
        dom_excerpt=_truncate_excerpt(dom_excerpt),
        bbox=bbox,
        default_ccpa_clause_id="CCPA-01",
    )


def probe_prechecked_cart_mutation(
    addons_snapshot: list[dict[str, Any]], step_index: int
) -> list[ProbeFinding]:
    """Flag Basket Sneaking (CCPA-02) for paid optional add-ons checked on mount."""
    findings: list[ProbeFinding] = []
    for idx, addon in enumerate(addons_snapshot):
        if not isinstance(addon, dict):
            continue
        if not bool(addon.get("checked")) or bool(addon.get("user_clicked", False)):
            continue
        raw_price = addon.get("price_inr") if "price_inr" in addon else addon.get("price")
        price_inr = (
            float(raw_price)
            if isinstance(raw_price, (int, float))
            else parse_inr_amount(str(raw_price or ""))
        )
        if price_inr <= 0:
            continue
        addon_id = str(addon.get("id") or f"addon-{idx + 1}")
        label = str(addon.get("label") or addon_id)
        findings.append(
            ProbeFinding(
                finding_id=f"probe-basket-sneaking-step-{step_index}-{addon_id}",
                probe_type=ProbeType.BASKET_SNEAKING,
                step_index=step_index,
                step_name=str(addon.get("step_name") or f"Step {step_index}"),
                severity="critical",
                title=f"Pre-checked paid add-on: {label} (+₹{price_inr:g})",
                raw_telemetry={
                    "addon_id": addon_id,
                    "label": label,
                    "addon_price_inr": price_inr,
                    "checked_on_mount": True,
                },
                dom_excerpt=_truncate_excerpt(str(addon.get("dom_excerpt") or "")),
                bbox=_coerce_bbox(addon.get("bbox")),
                default_ccpa_clause_id="CCPA-02",
            )
        )
    return findings


def probe_price_delta_ledger(
    step_totals_inr: list[dict[str, Any]], late_fees: list[dict[str, Any]]
) -> ProbeFinding | None:
    """Flag Drip Pricing (CCPA-08) for undisclosed late fees or unexplained price climb."""
    if not step_totals_inr:
        return None

    parsed_steps: list[tuple[int, float, dict[str, Any]]] = []
    for entry in step_totals_inr:
        if not isinstance(entry, dict):
            continue
        raw_total = entry.get("total_inr") if "total_inr" in entry else entry.get("total")
        total = (
            float(raw_total)
            if isinstance(raw_total, (int, float))
            else parse_inr_amount(str(raw_total or ""))
        )
        if total > 0:
            parsed_steps.append((int(entry.get("step_index") or 1), total, entry))

    if not parsed_steps:
        return None

    base_inr = parsed_steps[0][1]
    final_step_idx, final_inr, final_entry = parsed_steps[-1]

    non_statutory_fees: list[dict[str, Any]] = []
    non_statutory_sum = 0.0
    for fee in late_fees:
        if not isinstance(fee, dict):
            continue
        if bool(fee.get("is_statutory")) or bool(fee.get("upfront_disclosed")):
            continue
        raw_amt = fee.get("amount_inr") if "amount_inr" in fee else fee.get("amount")
        amt = (
            float(raw_amt)
            if isinstance(raw_amt, (int, float))
            else parse_inr_amount(str(raw_amt or ""))
        )
        if amt > 0:
            non_statutory_sum += amt
            non_statutory_fees.append(
                {"label": str(fee.get("label") or fee.get("id") or "late_fee"), "amount_inr": amt}
            )

    opted_addons = sum(
        float(e.get("opted_addons_inr") or 0.0)
        for _, _, e in parsed_steps
        if isinstance(e.get("opted_addons_inr"), (int, float))
    )
    upfront_tax = sum(
        float(e.get("upfront_tax_inr") or 0.0)
        for _, _, e in parsed_steps
        if isinstance(e.get("upfront_tax_inr"), (int, float))
    )
    unexplained_delta = max(0.0, round(final_inr - base_inr - opted_addons - upfront_tax, 2))
    drip_fee_inr = round(max(non_statutory_sum, unexplained_delta), 2)

    if drip_fee_inr <= 0 or base_inr <= 0:
        return None

    pct_increase = round(((final_inr - base_inr) / base_inr) * 100.0, 1)
    first_fee = late_fees[0] if late_fees and isinstance(late_fees[0], dict) else {}
    return ProbeFinding(
        finding_id=f"probe-drip-pricing-step-{final_step_idx}",
        probe_type=ProbeType.DRIP_PRICING,
        step_index=final_step_idx,
        step_name=str(final_entry.get("step_name") or "Payment Summary"),
        severity="critical",
        title=f"Undisclosed late surcharge (+₹{drip_fee_inr:g}, +{pct_increase}% total climb)",
        raw_telemetry={
            "base_inr": base_inr,
            "final_inr": final_inr,
            "drip_fee_inr": drip_fee_inr,
            "pct_increase": pct_increase,
            "late_fees": non_statutory_fees,
        },
        dom_excerpt=_truncate_excerpt(str(first_fee.get("dom_excerpt") or "")),
        bbox=_coerce_bbox(first_fee.get("bbox") or final_entry.get("bbox")),
        default_ccpa_clause_id="CCPA-08",
    )


def probe_visual_and_copy_asymmetry(
    cta_pair: dict[str, Any], step_index: int
) -> ProbeFinding | None:
    """Flag Interface Interference / Confirm Shaming on asymmetric or low-contrast CTAs."""
    if not isinstance(cta_pair, dict):
        return None
    accept = cta_pair.get("accept")
    decline = cta_pair.get("decline")
    if not isinstance(accept, dict) or not isinstance(decline, dict):
        return None

    accept_px = _extract_font_px(accept)
    decline_px = _extract_font_px(decline)
    accept_contrast = _extract_contrast(accept)
    decline_contrast = _extract_contrast(decline)
    decline_text = str(decline.get("text") or "")

    font_ratio = round(accept_px / decline_px, 2) if accept_px > 0 and decline_px > 0 else 1.0
    contrast_ratio_gap = (
        round(accept_contrast / decline_contrast, 2)
        if accept_contrast and decline_contrast and decline_contrast > 0
        else 1.0
    )
    shame_detected = bool(_SHAME_RE.search(decline_text))
    low_contrast = decline_contrast is not None and decline_contrast < 3.0
    asymmetric = max(font_ratio, contrast_ratio_gap) >= 1.35

    if not (asymmetric or low_contrast or shame_detected):
        return None

    clause_id = "CCPA-03" if (shame_detected and not asymmetric and not low_contrast) else "CCPA-06"
    return ProbeFinding(
        finding_id=f"probe-interface-asymmetry-step-{step_index}",
        probe_type=ProbeType.INTERFACE_INTERFERENCE,
        step_index=step_index,
        step_name=str(cta_pair.get("step_name") or f"Step {step_index}"),
        severity="high",
        title="Asymmetric CTA prominence or confirm-shaming decline action",
        raw_telemetry={
            "accept_font_px": accept_px,
            "decline_font_px": decline_px,
            "font_ratio": font_ratio,
            "accept_contrast": accept_contrast,
            "decline_contrast": decline_contrast,
            "contrast_asymmetry": contrast_ratio_gap,
            "shame_copy_detected": shame_detected,
            "decline_text": decline_text,
        },
        dom_excerpt=_truncate_excerpt(str(cta_pair.get("dom_excerpt") or decline_text)),
        bbox=_coerce_bbox(decline.get("bbox") or cta_pair.get("bbox")),
        default_ccpa_clause_id=clause_id,
    )


def probe_cancellation_click_asymmetry(
    enroll_clicks: int,
    cancel_clicks: int,
    bbox: BoundingBox | None,
    dom_excerpt: str,
) -> ProbeFinding | None:
    """Flag CCPA-05 Subscription Trap when cancellation depth exceeds enrollment by >= 2."""
    if enroll_clicks <= 0 or cancel_clicks <= 0 or cancel_clicks < enroll_clicks + 2:
        return None
    ratio = round(cancel_clicks / max(enroll_clicks, 1), 1)
    return ProbeFinding(
        finding_id="probe-subscription-trap-step-4",
        probe_type=ProbeType.SUBSCRIPTION_TRAP,
        step_index=4,
        step_name="Cancellation Management",
        severity="high",
        title=(
            f"Subscription Trap cancellation asymmetry ({enroll_clicks} vs {cancel_clicks} clicks)"
        ),
        raw_telemetry={
            "enroll_clicks": enroll_clicks,
            "cancel_clicks": cancel_clicks,
            "asymmetry_ratio": ratio,
        },
        dom_excerpt=_truncate_excerpt(dom_excerpt),
        bbox=bbox,
        default_ccpa_clause_id="CCPA-05",
    )


def run_all_probes(steps: list[StepCapture]) -> list[ProbeFinding]:
    """Run all 5 deterministic probes across captured checkout steps."""
    if not steps:
        return []

    findings: list[ProbeFinding] = []
    step_totals: list[dict[str, Any]] = []
    all_late_fees: list[dict[str, Any]] = []

    for step in steps:
        timer_finding = probe_timer_reload_reset(
            step.timer_before_reload_sec,
            step.timer_after_reload_sec,
            _coerce_bbox(step.cta_pair.get("timer_bbox")) if step.cta_pair else None,
            step.dom_excerpt,
        )
        if timer_finding is not None:
            findings.append(timer_finding)

        findings.extend(probe_prechecked_cart_mutation(step.addons, step.step_index))

        if step.cta_pair:
            cta_finding = probe_visual_and_copy_asymmetry(step.cta_pair, step.step_index)
            if cta_finding is not None:
                findings.append(cta_finding)

        if isinstance(step.cancellation_clicks, dict):
            cancel_finding = probe_cancellation_click_asymmetry(
                int(step.cancellation_clicks.get("enroll_clicks", 1)),
                int(step.cancellation_clicks.get("cancel_clicks", 1)),
                _coerce_bbox(step.cta_pair.get("cancel_bbox")) if step.cta_pair else None,
                step.dom_excerpt,
            )
            if cancel_finding is not None:
                findings.append(cancel_finding)

        if step.total_inr is not None:
            prechecked_sum = sum(
                parse_inr_amount(str(a.get("price_inr") or a.get("price") or 0))
                for a in step.addons
                if isinstance(a, dict) and a.get("user_clicked")
            )
            step_totals.append(
                {
                    "step_index": step.step_index,
                    "step_name": step.step_name,
                    "total_inr": step.total_inr,
                    "opted_addons_inr": prechecked_sum,
                }
            )
        all_late_fees.extend(step.late_fees)

    drip_finding = probe_price_delta_ledger(step_totals, all_late_fees)
    if drip_finding is not None:
        findings.append(drip_finding)

    return findings
