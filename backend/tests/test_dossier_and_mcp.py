"""Tests for SHA-256 Rule 4(15) dossier signing/tamper checks and FastMCP tools."""

from __future__ import annotations

import copy
import time

from app.mcp_server import mcp
from app.services import browser_runner


def _wait_for_run(client, run_id: str, timeout_s: float = 5.0) -> dict:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        res = client.get(f"/api/runs/{run_id}")
        assert res.status_code == 200
        data = res.json()["data"]
        if data["status"] in {"completed", "failed"}:
            return data
        time.sleep(0.02)
    raise AssertionError(f"Run {run_id} did not finish")


def test_compliant_dossier_signature_verifies_and_rejects_1_byte_tamper(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.setattr(browser_runner, "current_rss_mb", lambda: 999.0)

    start = client.post("/api/runs", json={"preset": "compliant"})
    run_id = start.json()["data"]["run_id"]
    _wait_for_run(client, run_id)

    dossier_res = client.get(f"/api/runs/{run_id}/dossier")
    assert dossier_res.status_code == 200
    dossier = dossier_res.json()["data"]
    assert dossier["certificate_eligible"] is True
    assert len(dossier["sha256"]) == 64
    assert len(dossier["ccpa_13_matrix"]) == 13
    assert all(row["status"] == "PASS" for row in dossier["ccpa_13_matrix"])

    manifest = {k: v for k, v in dossier.items() if k != "sha256"}
    verify_ok = client.post(
        "/api/dossiers/verify",
        json={"manifest": manifest, "sha256": dossier["sha256"]},
    )
    assert verify_ok.status_code == 200
    assert verify_ok.json()["data"]["valid"] is True

    # 1-byte mutation in manifest must fail SHA-256 verification
    tampered = copy.deepcopy(manifest)
    tampered["certificate_eligible"] = False
    verify_bad = client.post(
        "/api/dossiers/verify",
        json={"manifest": tampered, "sha256": dossier["sha256"]},
    )
    assert verify_bad.status_code == 200
    assert verify_bad.json()["data"]["valid"] is False

    html_res = client.get(f"/api/runs/{run_id}/dossier.html")
    assert html_res.status_code == 200
    assert "Rule 4(15) Compliant" in html_res.text
    assert dossier["sha256"] in html_res.text


def test_deceptive_dossier_not_eligible_and_rejects_telemetry_tamper(client, monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.setattr(browser_runner, "current_rss_mb", lambda: 999.0)

    start = client.post("/api/runs", json={"preset": "deceptive"})
    run_id = start.json()["data"]["run_id"]
    _wait_for_run(client, run_id)

    dossier = client.get(f"/api/runs/{run_id}/dossier").json()["data"]
    assert dossier["certificate_eligible"] is False
    manifest = {k: v for k, v in dossier.items() if k != "sha256"}

    tampered = copy.deepcopy(manifest)
    for log in tampered["probe_logs"]:
        if log.get("probe_type") == "drip_pricing":
            log["raw_telemetry"]["drip_fee_inr"] = 0
    res = client.post(
        "/api/dossiers/verify",
        json={"manifest": tampered, "sha256": dossier["sha256"]},
    )
    assert res.status_code == 200
    assert res.json()["data"]["valid"] is False


async def test_mcp_tools_registered_and_callable(monkeypatch):
    monkeypatch.setenv("LLM_MOCK", "1")
    monkeypatch.setattr(browser_runner, "current_rss_mb", lambda: 999.0)

    tools = await mcp.list_tools()
    tool_names = {t.name for t in tools}
    assert {
        "audit_checkout_funnel",
        "verify_rule4_dossier",
        "list_ccpa_rule4_clauses",
    }.issubset(tool_names)

    clauses_res = await mcp.call_tool("list_ccpa_rule4_clauses", {})
    assert len(clauses_res.structured_content["result"]) == 13

    audit_res = await mcp.call_tool(
        "audit_checkout_funnel",
        {"preset": "compliant", "privacy_mode": False},
    )
    payload = audit_res.structured_content
    assert payload["finding_count"] == 0
    dossier = payload["dossier"]
    assert dossier["certificate_eligible"] is True

    manifest = {k: v for k, v in dossier.items() if k != "sha256"}
    verify_res = await mcp.call_tool(
        "verify_rule4_dossier",
        {"manifest": manifest, "sha256": dossier["sha256"]},
    )
    assert verify_res.structured_content["valid"] is True
