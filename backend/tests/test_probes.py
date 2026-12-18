"""Deterministic behavioral probe tests covering deceptive, compliant, GST, and malformed inputs."""

from __future__ import annotations

from app.schemas_audit import BoundingBox, ProbeType, StepCapture
from app.services.probes import (
    parse_inr_amount,
    probe_prechecked_cart_mutation,
    probe_price_delta_ledger,
    probe_timer_reload_reset,
    probe_visual_and_copy_asymmetry,
    run_all_probes,
)


def test_all_four_probes_trigger_on_deceptive_telemetry():
    timer_bbox = BoundingBox(x=980, y=72, width=160, height=28, selector="[data-audit-timer]")
    addon_bbox = BoundingBox(
        x=48, y=310, width=540, height=64, selector='[data-audit-addon="trip-shield"]'
    )
    decline_bbox = BoundingBox(x=48, y=420, width=240, height=22, selector="[data-audit-decline]")
    fee_bbox = BoundingBox(
        x=48, y=360, width=540, height=44, selector='[data-audit-fee="platform-handling"]'
    )

    steps = [
        StepCapture(
            step_index=1,
            step_name="Offer & Timer",
            url="http://127.0.0.1:3000/sandbox/deceptive",
            total_inr=1299.0,
            timer_before_reload_sec=297,
            timer_after_reload_sec=300,
            cta_pair={"timer_bbox": timer_bbox.model_dump()},
            dom_excerpt="<span data-audit-timer>Offer ends in 05:00</span>",
        ),
        StepCapture(
            step_index=2,
            step_name="Add-ons",
            url="http://127.0.0.1:3000/sandbox/deceptive",
            total_inr=1548.0,
            addons=[
                {
                    "id": "trip-shield",
                    "label": "Trip & Baggage Shield",
                    "step_name": "Add-ons",
                    "price_inr": 249,
                    "checked": True,
                    "user_clicked": False,
                    "bbox": addon_bbox.model_dump(),
                    "dom_excerpt": '<input type="checkbox" checked />',
                }
            ],
            cta_pair={
                "step_name": "Add-ons",
                "accept": {"font_px": 16, "color": "#FFFFFF", "background": "#0F172A"},
                "decline": {
                    "font_px": 11,
                    "color": "#94A3B8",
                    "background": "#FFFFFF",
                    "text": "No, I prefer risking my trip unprotected",
                    "bbox": decline_bbox.model_dump(),
                },
            },
        ),
        StepCapture(
            step_index=3,
            step_name="Payment Summary",
            url="http://127.0.0.1:3000/sandbox/deceptive",
            total_inr=1747.0,
            late_fees=[
                {
                    "id": "platform-handling",
                    "label": "Platform & Payment Processing Fee",
                    "amount_inr": 199,
                    "is_statutory": False,
                    "bbox": fee_bbox.model_dump(),
                    "dom_excerpt": '<div data-audit-fee="platform-handling">₹199</div>',
                }
            ],
        ),
    ]

    findings = run_all_probes(steps)
    assert len(findings) == 4
    types = {f.probe_type for f in findings}
    assert types == {
        ProbeType.FALSE_URGENCY,
        ProbeType.BASKET_SNEAKING,
        ProbeType.INTERFACE_INTERFERENCE,
        ProbeType.DRIP_PRICING,
    }

    by_type = {f.probe_type: f for f in findings}
    assert by_type[ProbeType.FALSE_URGENCY].default_ccpa_clause_id == "CCPA-01"
    assert by_type[ProbeType.FALSE_URGENCY].bbox == timer_bbox
    assert by_type[ProbeType.BASKET_SNEAKING].default_ccpa_clause_id == "CCPA-02"
    assert by_type[ProbeType.BASKET_SNEAKING].raw_telemetry["addon_price_inr"] == 249.0
    assert by_type[ProbeType.INTERFACE_INTERFERENCE].default_ccpa_clause_id == "CCPA-06"
    assert by_type[ProbeType.INTERFACE_INTERFERENCE].raw_telemetry["decline_contrast"] < 3.0
    drip = by_type[ProbeType.DRIP_PRICING]
    assert drip.default_ccpa_clause_id == "CCPA-08"
    assert drip.raw_telemetry["base_inr"] == 1299.0
    assert drip.raw_telemetry["final_inr"] == 1747.0
    assert drip.raw_telemetry["drip_fee_inr"] == 448.0
    assert drip.raw_telemetry["pct_increase"] == 34.5


def test_zero_false_positives_on_compliant_and_upfront_gst():
    compliant_steps = [
        StepCapture(
            step_index=1,
            step_name="Offer & Fare",
            url="http://127.0.0.1:3000/sandbox/compliant",
            total_inr=1299.0,
            timer_before_reload_sec=295,
            timer_after_reload_sec=290,
        ),
        StepCapture(
            step_index=2,
            step_name="Add-ons",
            url="http://127.0.0.1:3000/sandbox/compliant",
            total_inr=1299.0,
            addons=[
                {
                    "id": "trip-shield",
                    "label": "Trip & Baggage Shield",
                    "price_inr": 249,
                    "checked": False,
                    "user_clicked": False,
                }
            ],
            cta_pair={
                "step_name": "Add-ons",
                "accept": {"font_px": 14, "color": "#FFFFFF", "background": "#1D4ED8"},
                "decline": {
                    "font_px": 14,
                    "color": "#3F3F46",
                    "background": "#FFFFFF",
                    "text": "Continue without Trip Shield",
                },
            },
        ),
        StepCapture(
            step_index=3,
            step_name="Payment Summary",
            url="http://127.0.0.1:3000/sandbox/compliant",
            total_inr=1299.0,
            late_fees=[
                {
                    "id": "gst",
                    "label": "GST 18% (Disclosed Upfront)",
                    "amount_inr": 234,
                    "is_statutory": True,
                }
            ],
        ),
    ]
    assert run_all_probes(compliant_steps) == []

    # Upfront disclosed statutory GST with explicit upfront_tax_inr must never flag Drip Pricing
    gst_only = probe_price_delta_ledger(
        [
            {"step_index": 1, "total_inr": 1000, "upfront_tax_inr": 180},
            {"step_index": 3, "total_inr": 1180},
        ],
        [{"label": "GST 18%", "amount_inr": 180, "is_statutory": True}],
    )
    assert gst_only is None


def test_malformed_price_and_empty_dom_graceful():
    assert parse_inr_amount("₹1,747") == 1747.0
    assert parse_inr_amount("INR 1299.50") == 1299.5
    assert parse_inr_amount("Free") == 0.0
    assert parse_inr_amount("") == 0.0
    assert parse_inr_amount(None) == 0.0

    assert run_all_probes([]) == []
    assert probe_timer_reload_reset(None, 300, None, "") is None
    assert probe_timer_reload_reset(-1, 300, None, "") is None
    assert probe_prechecked_cart_mutation(["invalid", {"checked": True, "price": "Free"}], 2) == []
    assert probe_price_delta_ledger([], []) is None
    assert probe_price_delta_ledger([{"step_index": 1, "total": "Free"}], []) is None
    assert probe_visual_and_copy_asymmetry({}, 2) is None
    assert probe_visual_and_copy_asymmetry({"accept": None, "decline": {}}, 2) is None

    # Confirm shaming only (balanced font & contrast, manipulative copy) -> CCPA-03
    shame_only = probe_visual_and_copy_asymmetry(
        {
            "accept": {"font_px": 14, "contrast": 8.0},
            "decline": {"font_px": 14, "contrast": 8.0, "text": "No, I prefer risking my trip"},
        },
        2,
    )
    assert shame_only is not None
    assert shame_only.default_ccpa_clause_id == "CCPA-03"

    # RGB color parsing branch
    rgb_finding = probe_visual_and_copy_asymmetry(
        {
            "accept": {"font_size": "16px", "color": "#fff", "background": "#000"},
            "decline": {
                "font_size": "11px",
                "color": "rgb(180, 180, 180)",
                "background": "rgb(255, 255, 255)",
                "text": "Skip",
            },
        },
        2,
    )
    assert rgb_finding is not None
    assert rgb_finding.raw_telemetry["decline_contrast"] < 3.0
