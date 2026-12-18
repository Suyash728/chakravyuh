#!/usr/bin/env python3
"""Zero-dependency CI compliance gate for India CCPA Rule 4(15) audits.

Usage:
  python3 scripts/chakravyuh_gate.py --api http://localhost:8787 \
    --target http://127.0.0.1:3000/sandbox/compliant --out dossier.json
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


def canonical_json_bytes(manifest: dict[str, Any]) -> bytes:
    """Serialize manifest deterministically to canonical UTF-8 JSON bytes."""
    clean = {k: v for k, v in manifest.items() if k != "sha256"}
    return json.dumps(clean, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def verify_local_sha256(dossier: dict[str, Any]) -> tuple[bool, str]:
    """Verify dossier SHA-256 digest offline using canonical UTF-8 JSON."""
    expected = str(dossier.get("sha256") or "").strip().lower()
    if len(expected) != 64:
        return False, "Missing or invalid SHA-256 digest length"
    actual = hashlib.sha256(canonical_json_bytes(dossier)).hexdigest()
    if not hmac.compare_digest(actual, expected):
        return False, f"SHA-256 mismatch (expected {expected}, got {actual})"
    return True, "SHA-256 Match"


def _http_json(
    url: str,
    *,
    method: str = "GET",
    body: dict[str, Any] | None = None,
    timeout: float = 15.0,
) -> dict[str, Any]:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Unsupported API scheme: {parsed.scheme!r}")
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
        payload = json.loads(resp.read().decode("utf-8"))
    if not isinstance(payload, dict) or not payload.get("ok"):
        raise RuntimeError(f"API error from {url}: {payload!r}")
    return dict(payload["data"])


def _infer_preset(target: str, explicit: str | None) -> str:
    if explicit:
        return explicit
    path = urllib.parse.urlparse(target).path.rstrip("/")
    if path.endswith("/sandbox/deceptive"):
        return "deceptive"
    if path.endswith("/sandbox/compliant"):
        return "compliant"
    return "custom"


def format_summary_table(dossier: dict[str, Any], sha_valid: bool, sha_detail: str) -> str:
    """Format a compact tabular compliance summary for CI logs."""
    lines = [
        f"Target URL   : {dossier.get('target_url', '')}",
        f"Regulation   : {dossier.get('regulation', '')}",
        f"Eligible     : {bool(dossier.get('certificate_eligible'))}",
        f"SHA-256 Valid: {sha_valid} ({sha_detail})",
        "",
        f"{'Clause':<10} {'Status':<8} {'Title'}",
        f"{'-' * 10} {'-' * 8} {'-' * 40}",
    ]
    for row in dossier.get("ccpa_13_matrix", []):
        if row.get("status") == "FAIL":
            lines.append(f"{row.get('clause_id', '')!s:<10} {'FAIL':<8} {row.get('name', '')}")
    if not any(row.get("status") == "FAIL" for row in dossier.get("ccpa_13_matrix", [])):
        lines.append(f"{'CCPA-01..13':<10} {'PASS':<8} Zero dark-pattern violations detected")
    return "\n".join(lines)


def evaluate_dossier_gate(
    dossier: dict[str, Any],
    *,
    remote_valid: bool = True,
    out_path: str | None = None,
) -> int:
    """Persist optional dossier output, print summary, and return CI exit code (0 or 1)."""
    local_ok, detail = verify_local_sha256(dossier)
    if out_path:
        Path(out_path).write_text(json.dumps(dossier, indent=2) + "\n", encoding="utf-8")

    sha_valid = local_ok and remote_valid
    effective_detail = detail if not local_ok else ("Verified" if remote_valid else "Remote reject")
    print(format_summary_table(dossier, sha_valid, effective_detail))

    eligible = bool(dossier.get("certificate_eligible"))
    violations = dossier.get("probe_logs") or []
    if eligible and len(violations) == 0 and sha_valid:
        return 0
    return 1


def run_gate(
    *,
    api: str,
    target: str,
    out_path: str | None = None,
    preset: str | None = None,
    privacy_mode: bool = False,
    timeout_s: float = 90.0,
) -> int:
    """Trigger an audit against Chakravyuh API, verify dossier, and return exit code."""
    base = api.rstrip("/")
    chosen_preset = _infer_preset(target, preset)
    run_meta = _http_json(
        f"{base}/api/runs",
        method="POST",
        body={
            "target_url": target,
            "preset": chosen_preset,
            "privacy_mode": privacy_mode,
        },
    )
    run_id = str(run_meta["run_id"])

    deadline = time.monotonic() + timeout_s
    status_data: dict[str, Any] = {}
    while time.monotonic() < deadline:
        status_data = _http_json(f"{base}/api/runs/{run_id}")
        if status_data.get("status") in {"completed", "failed"}:
            break
        time.sleep(0.5)
    else:
        print(f"Timed out waiting for run {run_id}", file=sys.stderr)
        return 1

    if status_data.get("status") != "completed":
        print(f"Audit run failed: {status_data.get('error')}", file=sys.stderr)
        return 1

    dossier = _http_json(f"{base}/api/runs/{run_id}/dossier")
    manifest = {k: v for k, v in dossier.items() if k != "sha256"}
    verify_res = _http_json(
        f"{base}/api/dossiers/verify",
        method="POST",
        body={"manifest": manifest, "sha256": dossier.get("sha256", "")},
    )
    return evaluate_dossier_gate(
        dossier,
        remote_valid=bool(verify_res.get("valid")),
        out_path=out_path,
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint parsing flags and returning 0 on compliance, 1 on failure."""
    parser = argparse.ArgumentParser(description="Chakravyuh CCPA Rule 4(15) CI compliance gate")
    parser.add_argument("--api", default="http://localhost:8787", help="Chakravyuh API base URL")
    parser.add_argument("--target", required=True, help="Target checkout URL to audit")
    parser.add_argument("--out", default=None, help="Optional output path for signed dossier JSON")
    parser.add_argument("--preset", choices=["deceptive", "compliant", "custom"], default=None)
    parser.add_argument("--privacy-mode", action="store_true", help="Restrict routing to local GPU")
    parser.add_argument("--timeout", type=float, default=90.0, help="Run timeout in seconds")
    args = parser.parse_args(argv)

    try:
        return run_gate(
            api=args.api,
            target=args.target,
            out_path=args.out,
            preset=args.preset,
            privacy_mode=args.privacy_mode,
            timeout_s=args.timeout,
        )
    except (urllib.error.URLError, RuntimeError, ValueError, OSError) as exc:
        print(f"CI gate execution error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
