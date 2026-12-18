"""FastMCP server exposing Chakravyuh checkout auditing and dossier verification tools."""

from __future__ import annotations

from typing import Any, Literal

from fastmcp import FastMCP

from app.agents.graph import create_audit_run, execute_audit_run, get_run_record
from app.schemas_audit import AuditRunRequest, load_ccpa_rules
from app.services.dossier import verify_dossier_signature

mcp = FastMCP("chakravyuh")


@mcp.tool()
async def audit_checkout_funnel(
    target_url: str | None = None,
    preset: Literal["deceptive", "compliant", "custom"] = "deceptive",
    privacy_mode: bool = False,
) -> dict[str, Any]:
    """Run deterministic behavioral probes on a checkout funnel and return findings + dossier."""
    req = AuditRunRequest(target_url=target_url, preset=preset, privacy_mode=privacy_mode)
    run_id, safe_url = create_audit_run(req)
    await execute_audit_run(run_id, req, safe_url)
    record = get_run_record(run_id) or {}
    return {
        "run_id": run_id,
        "status": record.get("status"),
        "target_url": safe_url,
        "execution_mode": record.get("execution_mode"),
        "finding_count": len(record.get("findings") or []),
        "findings": record.get("findings") or [],
        "dossier": record.get("dossier"),
    }


@mcp.tool()
def verify_rule4_dossier(manifest: dict[str, Any], sha256: str) -> dict[str, Any]:
    """Verify canonical JSON manifest integrity against its expected SHA-256 signature."""
    valid, reason = verify_dossier_signature(manifest, sha256)
    return {"valid": valid, "reason": reason}


@mcp.tool()
def list_ccpa_rule4_clauses() -> list[dict[str, str]]:
    """Return all 13 Indian CCPA 2023 Annexure-1 dark-pattern clauses and Rule 4(15) duties."""
    return load_ccpa_rules()


mcp_http_app = mcp.http_app(path="/")
