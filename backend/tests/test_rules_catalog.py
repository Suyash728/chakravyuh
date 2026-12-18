"""Tests for CCPA Annexure-1 statutory rulebook endpoint and audit Pydantic schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas_audit import BoundingBox, ProbeFinding, ProbeType, load_ccpa_rules

EXPECTED_CCPA_NAMES = [
    "False Urgency",
    "Basket Sneaking",
    "Confirm Shaming",
    "Forced Action",
    "Subscription Trap",
    "Interface Interference",
    "Bait and Switch",
    "Drip Pricing",
    "Disguised Advertisement",
    "Nagging",
    "Trick Question",
    "SaaS Billing",
    "Rogue Malwares",
]


def test_get_rules_returns_all_13_ccpa_clauses(client):
    res = client.get("/api/rules")
    assert res.status_code == 200
    body = res.json()
    assert body["success"] is True
    assert body["error"] is None
    data = body["data"]
    assert data["mandate_effective_date"] == "2027-01-01"
    assert "Rule 4(15)" in data["regulation"]
    clauses = data["clauses"]
    assert len(clauses) == 13
    assert [c["clause_id"] for c in clauses] == [f"CCPA-{i:02d}" for i in range(1, 14)]
    assert [c["name"] for c in clauses] == EXPECTED_CCPA_NAMES
    for clause in clauses:
        assert clause["penalty_reference"] == "Sec 89 CPA 2019 (up to INR 10L / 50L)"
        assert clause["statutory_summary"]
        assert clause["rule4_15_obligation"]


def test_probe_finding_schema_rejects_oversized_dom_excerpt():
    bbox = BoundingBox(x=10.0, y=20.0, width=200.0, height=40.0, selector="[data-audit-addon]")
    valid = ProbeFinding(
        finding_id="f-1",
        probe_type=ProbeType.BASKET_SNEAKING,
        step_index=2,
        step_name="Add-ons",
        severity="critical",
        title="Pre-checked Trip Shield",
        raw_telemetry={"addon_inr": 249},
        dom_excerpt="<div>Trip Shield</div>",
        bbox=bbox,
        default_ccpa_clause_id="CCPA-02",
    )
    assert valid.default_ccpa_clause_id == "CCPA-02"

    with pytest.raises(ValidationError):
        ProbeFinding(
            finding_id="f-2",
            probe_type=ProbeType.BASKET_SNEAKING,
            step_index=2,
            step_name="Add-ons",
            severity="critical",
            title="Oversized excerpt",
            raw_telemetry={},
            dom_excerpt="x" * 1201,
            bbox=None,
            default_ccpa_clause_id="CCPA-02",
        )


def test_probe_finding_schema_rejects_invalid_severity():
    with pytest.raises(ValidationError):
        ProbeFinding(
            finding_id="f-3",
            probe_type=ProbeType.DRIP_PRICING,
            step_index=3,
            step_name="Payment",
            severity="low",
            title="Invalid severity",
            raw_telemetry={},
            dom_excerpt="<div>fee</div>",
            bbox=None,
            default_ccpa_clause_id="CCPA-08",
        )


def test_load_ccpa_rules_matches_catalog():
    rules = load_ccpa_rules()
    assert len(rules) == 13
    assert rules[0]["clause_id"] == "CCPA-01"
    assert rules[-1]["clause_id"] == "CCPA-13"
