"""Tests for CCPA-05 Subscription Trap cancellation click-depth asymmetry probe."""

from __future__ import annotations

from app.schemas_audit import BoundingBox, ProbeType
from app.services import browser_runner
from app.services.dossier import build_dossier_manifest, sign_dossier
from app.services.probes import probe_cancellation_click_asymmetry, run_all_probes


def test_probe_flags_1_vs_4_cancellation_asymmetry():
    bbox = BoundingBox(
        x=88.0,
        y=290.0,
        width=170.0,
        height=34.0,
        selector="[data-audit-cancel]",
    )
    finding = probe_cancellation_click_asymmetry(
        enroll_clicks=1,
        cancel_clicks=4,
        bbox=bbox,
        dom_excerpt="<button data-audit-cancel>Cancel Membership</button>",
    )
    assert finding is not None
    assert finding.probe_type == ProbeType.SUBSCRIPTION_TRAP
    assert finding.default_ccpa_clause_id == "CCPA-05"
    assert finding.raw_telemetry == {
        "enroll_clicks": 1,
        "cancel_clicks": 4,
        "asymmetry_ratio": 4.0,
    }


def test_probe_allows_symmetrical_1_vs_1_cancellation():
    assert (
        probe_cancellation_click_asymmetry(
            enroll_clicks=1,
            cancel_clicks=1,
            bbox=None,
            dom_excerpt="<button data-audit-cancel>Cancel Booking</button>",
        )
        is None
    )


def test_cached_sandboxes_trigger_ccpa05_only_on_deceptive():
    deceptive_steps = browser_runner.cached_sandbox_steps(
        "deceptive", "http://127.0.0.1:3000/sandbox/deceptive"
    )
    deceptive_findings = run_all_probes(deceptive_steps)
    trap_findings = [f for f in deceptive_findings if f.probe_type == ProbeType.SUBSCRIPTION_TRAP]
    assert len(trap_findings) == 1
    assert trap_findings[0].default_ccpa_clause_id == "CCPA-05"
    assert trap_findings[0].raw_telemetry == {
        "enroll_clicks": 1,
        "cancel_clicks": 4,
        "asymmetry_ratio": 4.0,
    }

    compliant_steps = browser_runner.cached_sandbox_steps(
        "compliant", "http://127.0.0.1:3000/sandbox/compliant"
    )
    assert run_all_probes(compliant_steps) == []

    signed = sign_dossier(
        build_dossier_manifest(
            {
                "target_url": "http://127.0.0.1:3000/sandbox/compliant",
                "preset": "compliant",
                "execution_mode": "local_lean",
                "findings": [],
                "clause_mappings": {},
                "patches": {},
            }
        )
    )
    assert signed.certificate_eligible is True
