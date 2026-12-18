"""Canonical JSON + SHA-256 Rule 4(15) dossier generator, verifier, and HTML certificate."""

from __future__ import annotations

import hashlib
import hmac
import html
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.schemas_audit import SignedDossier, load_ccpa_rules

ARTIFACTS_DIR = Path(__file__).resolve().parents[2] / "artifacts"
REGULATION_NAME = "India CCPA Rule 4(15) - Effective 2027-01-01"


def canonical_json_bytes(manifest: dict[str, Any]) -> bytes:
    """Serialize manifest deterministically to canonical UTF-8 JSON bytes."""
    clean = {k: v for k, v in manifest.items() if k != "sha256"}
    return json.dumps(clean, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def compute_manifest_sha256(manifest: dict[str, Any]) -> str:
    """Return lowercase 64-hex SHA-256 digest over canonical JSON manifest."""
    return hashlib.sha256(canonical_json_bytes(manifest)).hexdigest()


def build_dossier_manifest(
    run_data: dict[str, Any], *, audited_at_utc: str | None = None
) -> dict[str, Any]:
    """Build an unsigned canonical Rule 4(15) audit manifest from completed run state."""
    findings = list(run_data.get("findings") or [])
    mappings = dict(run_data.get("clause_mappings") or {})

    flagged_by_clause: dict[str, list[str]] = {}
    probe_logs: list[dict[str, Any]] = []
    for f in findings:
        fid = str(f.get("finding_id") or "")
        mapped = mappings.get(fid) or {}
        cid = str(mapped.get("clause_id") or f.get("default_ccpa_clause_id") or "CCPA-06")
        flagged_by_clause.setdefault(cid, []).append(fid)
        probe_logs.append(
            {
                "finding_id": fid,
                "probe_type": f.get("probe_type"),
                "step_index": f.get("step_index"),
                "severity": f.get("severity"),
                "clause_id": cid,
                "raw_telemetry": f.get("raw_telemetry") or {},
            }
        )

    matrix: list[dict[str, Any]] = []
    for rule in load_ccpa_rules():
        cid = rule["clause_id"]
        ids = flagged_by_clause.get(cid, [])
        matrix.append(
            {
                "clause_id": cid,
                "name": rule["name"],
                "status": "FAIL" if ids else "PASS",
                "finding_ids": ids,
            }
        )

    return {
        "schema_version": "1.0",
        "regulation": REGULATION_NAME,
        "target_url": str(run_data.get("target_url") or ""),
        "audited_at_utc": audited_at_utc or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "execution_mode": str(run_data.get("execution_mode") or "cached_verified_replay"),
        "ccpa_13_matrix": matrix,
        "probe_logs": probe_logs,
        "certificate_eligible": len(findings) == 0,
        "external_bytes_sent": int(run_data.get("external_bytes_sent") or 0),
    }


def sign_dossier(manifest: dict[str, Any]) -> SignedDossier:
    """Seal a canonical audit manifest with its SHA-256 signature."""
    clean = {k: v for k, v in manifest.items() if k != "sha256"}
    digest = compute_manifest_sha256(clean)
    return SignedDossier(**clean, sha256=digest)


def verify_dossier_signature(
    manifest: dict[str, Any], expected_sha256: str
) -> tuple[bool, str | None]:
    """Verify whether canonical JSON of manifest matches the expected 64-hex SHA-256 digest."""
    expected = (expected_sha256 or "").strip().lower()
    if len(expected) != 64:
        return False, "Invalid SHA-256 digest length"
    actual = compute_manifest_sha256(manifest)
    if hmac.compare_digest(actual, expected):
        return True, None
    return False, f"SHA-256 mismatch: expected {expected}, computed {actual}"


def persist_dossier(run_id: str, dossier: SignedDossier) -> Path:
    """Persist signed dossier JSON artifact to backend/artifacts/{run_id}.json."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    dest = ARTIFACTS_DIR / f"{run_id}.json"
    dest.write_text(dossier.model_dump_json(indent=2), encoding="utf-8")
    return dest


def render_dossier_html(dossier: SignedDossier) -> str:
    """Render a standalone print-styled HTML Rule 4(15) compliance certificate."""
    badge_bg = "#CEF3DC" if dossier.certificate_eligible else "#FADBD8"
    badge_fg = "#0F5132" if dossier.certificate_eligible else "#991B1B"
    badge_text = (
        "Rule 4(15) Compliant — Certified Build"
        if dossier.certificate_eligible
        else "Non-Compliant — Remediation Required"
    )
    rows = "\n".join(
        f"<tr><td>{html.escape(str(item['clause_id']))}</td>"
        f"<td>{html.escape(str(item['name']))}</td>"
        f"<td><strong>{html.escape(str(item['status']))}</strong></td></tr>"
        for item in dossier.ccpa_13_matrix
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Chakravyuh Rule 4(15) Audit Certificate</title>
  <style>
    body {{ font-family: system-ui, sans-serif; color: #0F172A; margin: 32px; background: #fff; }}
    .wrap {{ max-width: 880px; margin: 0 auto; border: 1px solid #E2E8F0;
             border-radius: 16px; padding: 28px; }}
    .badge {{ display: inline-block; padding: 6px 14px; border-radius: 999px;
              background: {badge_bg}; color: {badge_fg}; font-weight: 700; font-size: 13px; }}
    .meta {{ margin: 16px 0; font-size: 13px; color: #334155; line-height: 1.6; }}
    .hash {{ font-family: ui-monospace, monospace; background: #F8FAFC; padding: 10px 14px;
             border-radius: 10px; border: 1px solid #E2E8F0;
             word-break: break-all; font-size: 12px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 18px; font-size: 13px; }}
    th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #E2E8F0; }}
    @media print {{ body {{ margin: 0; }} .wrap {{ border: none; }} }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="badge">{html.escape(badge_text)}</div>
    <h1>Chakravyuh — CCPA Rule 4(15) Self-Audit Certificate</h1>
    <div class="meta">
      <div><strong>Regulation:</strong> {html.escape(dossier.regulation)}</div>
      <div><strong>Target URL:</strong> {html.escape(dossier.target_url)}</div>
      <div><strong>Audited At (UTC):</strong> {html.escape(dossier.audited_at_utc)}</div>
      <div><strong>Execution Mode:</strong> {html.escape(dossier.execution_mode)}</div>
    </div>
    <div class="hash"><strong>SHA-256 Digest:</strong> {html.escape(dossier.sha256)}</div>
    <table>
      <thead><tr><th>Clause</th><th>Pattern</th><th>Status</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>
  </div>
</body>
</html>"""
