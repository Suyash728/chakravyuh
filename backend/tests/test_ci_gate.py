"""Tests for scripts/chakravyuh_gate.py CLI compliance gate exit codes."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from app.services.dossier import build_dossier_manifest, sign_dossier

_SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "chakravyuh_gate.py"
_SPEC = importlib.util.spec_from_file_location("chakravyuh_gate", _SCRIPT_PATH)
assert _SPEC and _SPEC.loader
chakravyuh_gate = importlib.util.module_from_spec(_SPEC)
sys.modules["chakravyuh_gate"] = chakravyuh_gate
_SPEC.loader.exec_module(chakravyuh_gate)


def _signed_compliant_dossier() -> dict:
    manifest = build_dossier_manifest(
        {
            "target_url": "http://127.0.0.1:3000/sandbox/compliant",
            "preset": "compliant",
            "execution_mode": "local_lean",
            "findings": [],
            "clause_mappings": {},
            "patches": {},
        }
    )
    return sign_dossier(manifest).model_dump()


def _signed_deceptive_dossier() -> dict:
    manifest = build_dossier_manifest(
        {
            "target_url": "http://127.0.0.1:3000/sandbox/deceptive",
            "preset": "deceptive",
            "execution_mode": "local_lean",
            "findings": [
                {
                    "finding_id": "probe-drip-pricing-step-3",
                    "probe_type": "drip_pricing",
                    "step_index": 3,
                    "step_name": "Payment Summary",
                    "severity": "critical",
                    "title": "Undisclosed late surcharge (+₹199)",
                    "raw_telemetry": {"drip_fee_inr": 199.0},
                    "default_ccpa_clause_id": "CCPA-08",
                }
            ],
            "clause_mappings": {
                "probe-drip-pricing-step-3": {
                    "clause_id": "CCPA-08",
                    "clause_name": "Drip Pricing",
                }
            },
            "patches": {},
        }
    )
    return sign_dossier(manifest).model_dump()


def test_cli_gate_exits_1_on_deceptive_and_0_on_compliant(monkeypatch, tmp_path, capsys):
    for label, payload, expected_rc in (
        ("deceptive", _signed_deceptive_dossier(), 1),
        ("compliant", _signed_compliant_dossier(), 0),
    ):
        out_file = tmp_path / f"{label}.json"

        def fake_http_json(
            url: str,
            *,
            method: str = "GET",
            body=None,
            timeout: float = 15.0,
            _label: str = label,
            _payload: dict = payload,
        ):
            if url.endswith("/api/runs") and method == "POST":
                return {"run_id": f"run-{_label}"}
            if url.endswith(f"/api/runs/run-{_label}"):
                return {"run_id": f"run-{_label}", "status": "completed"}
            if url.endswith(f"/api/runs/run-{_label}/dossier"):
                return _payload
            if url.endswith("/api/dossiers/verify"):
                return {"valid": True, "reason": None}
            raise AssertionError(f"Unexpected URL {url}")

        monkeypatch.setattr(chakravyuh_gate, "_http_json", fake_http_json)
        rc = chakravyuh_gate.main(
            [
                "--api",
                "http://localhost:8787",
                "--target",
                payload["target_url"],
                "--out",
                str(out_file),
            ]
        )
        assert rc == expected_rc
        saved = json.loads(out_file.read_text(encoding="utf-8"))
        assert saved["sha256"] == payload["sha256"]
        captured = capsys.readouterr().out
        assert payload["target_url"] in captured


def test_cli_gate_exits_1_when_sha256_tampered():
    tampered = _signed_compliant_dossier()
    tampered["certificate_eligible"] = True
    tampered["sha256"] = "0" * 64
    assert chakravyuh_gate.evaluate_dossier_gate(tampered, remote_valid=True) == 1
