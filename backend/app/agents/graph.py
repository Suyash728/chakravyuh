"""LangGraph orchestrator and run store for streaming checkout dark-pattern audits."""

from __future__ import annotations

import asyncio
import os
import threading
import time
import uuid
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from app.schemas_audit import (
    AuditRunRequest,
    CCPAClauseMapping,
    ProbeFinding,
    RemediationPatch,
    StepCapture,
)
from app.services import browser_runner, ccpa_mapper, dossier, probes, trace
from app.services.url_guard import SSRFBlockedError, validate_audit_url

_RUN_LOCK = threading.Lock()
_RUN_STORE: dict[str, dict[str, Any]] = {}


class AuditGraphState(TypedDict, total=False):
    run_id: str
    target_url: str
    preset: Literal["deceptive", "compliant", "custom"]
    privacy_mode: bool
    execution_mode: Literal["cdp", "local_lean", "cached_verified_replay"]
    steps: list[StepCapture]
    findings: list[ProbeFinding]
    clause_mappings: dict[str, CCPAClauseMapping]
    patches: dict[str, RemediationPatch]
    external_bytes_sent: int
    dossier: dict[str, Any] | None
    error: str | None


def resolve_target_url(req: AuditRunRequest) -> str:
    """Resolve the target checkout URL from preset or custom input."""
    sandbox_base = os.environ.get("SANDBOX_BASE_URL", "http://127.0.0.1:3000").rstrip("/")
    if req.preset == "deceptive":
        return f"{sandbox_base}/sandbox/deceptive"
    if req.preset == "compliant":
        return f"{sandbox_base}/sandbox/compliant"
    if not req.target_url:
        raise SSRFBlockedError("target_url is required when preset is 'custom'")
    return req.target_url


def _node_validate_target(state: AuditGraphState) -> AuditGraphState:
    t0 = time.perf_counter()
    run_id = state["run_id"]
    sandbox_base = os.environ.get("SANDBOX_BASE_URL", "http://127.0.0.1:3000")
    try:
        safe_url = validate_audit_url(state["target_url"], sandbox_base)
    except SSRFBlockedError as exc:
        ms = int((time.perf_counter() - t0) * 1000)
        trace.emit(run_id, "validate_target", "error", ms=ms, detail=str(exc))
        return {"error": str(exc)}

    ms = int((time.perf_counter() - t0) * 1000)
    trace.emit(run_id, "validate_target", "done", ms=ms, target_url=safe_url)
    return {"target_url": safe_url}


def _route_after_validate(state: AuditGraphState) -> str:
    return "end" if state.get("error") else "walk_and_probe_funnel"


async def _node_walk_and_probe_funnel(state: AuditGraphState) -> AuditGraphState:
    t0 = time.perf_counter()
    run_id = state["run_id"]
    steps, execution_mode = await browser_runner.run_checkout_funnel(
        state["target_url"],
        state.get("preset", "custom"),
        run_id,
    )
    findings = probes.run_all_probes(steps)
    ms = int((time.perf_counter() - t0) * 1000)

    trace.emit(
        run_id,
        "walk_and_probe_funnel",
        "done",
        ms=ms,
        execution_mode=execution_mode,
        step_count=len(steps),
        probe_count=len(findings),
    )
    for finding in findings:
        trace.emit(
            run_id,
            "probe_completed",
            "violation",
            ms=0,
            finding_id=finding.finding_id,
            probe_type=finding.probe_type.value,
            step_index=finding.step_index,
            clause_id=finding.default_ccpa_clause_id,
            bounding_box=finding.bbox.model_dump() if finding.bbox else None,
        )

    return {
        "execution_mode": execution_mode,  # type: ignore[typeddict-item]
        "steps": steps,
        "findings": findings,
    }


def _route_after_probes(state: AuditGraphState) -> str:
    findings = state.get("findings") or []
    return "seal_rule4_dossier" if len(findings) == 0 else "map_ccpa_clauses"


def _node_map_ccpa_clauses(state: AuditGraphState) -> AuditGraphState:
    t0 = time.perf_counter()
    run_id = state["run_id"]
    privacy_mode = bool(state.get("privacy_mode", False))
    mappings: dict[str, CCPAClauseMapping] = {}
    last_tier: str | None = None
    ext_bytes = int(state.get("external_bytes_sent") or 0)
    for finding in state.get("findings") or []:
        mapped = ccpa_mapper.map_finding_to_ccpa_clause(finding, privacy_mode=privacy_mode)
        mappings[finding.finding_id] = mapped
        last_tier = mapped.tier_used
        ext_bytes += mapped.external_bytes_sent

    ms = int((time.perf_counter() - t0) * 1000)
    trace.emit(
        run_id,
        "map_ccpa_clauses",
        "done",
        tier_used=last_tier,
        ms=ms,
        mapped_count=len(mappings),
        external_bytes_sent=ext_bytes,
    )
    return {"clause_mappings": mappings, "external_bytes_sent": ext_bytes}


def _node_generate_remediation_diffs(state: AuditGraphState) -> AuditGraphState:
    t0 = time.perf_counter()
    run_id = state["run_id"]
    privacy_mode = bool(state.get("privacy_mode", False))
    mappings = state.get("clause_mappings") or {}
    patches: dict[str, RemediationPatch] = {}
    last_tier: str | None = None
    ext_bytes = int(state.get("external_bytes_sent") or 0)

    for finding in state.get("findings") or []:
        mapping = mappings[finding.finding_id]
        patch = ccpa_mapper.generate_remediation_patch(finding, mapping, privacy_mode=privacy_mode)
        patches[finding.finding_id] = patch
        last_tier = patch.tier_used
        ext_bytes += patch.external_bytes_sent

    ms = int((time.perf_counter() - t0) * 1000)
    trace.emit(
        run_id,
        "generate_remediation_diffs",
        "done",
        tier_used=last_tier,
        ms=ms,
        patch_count=len(patches),
        external_bytes_sent=ext_bytes,
    )
    return {"patches": patches, "external_bytes_sent": ext_bytes}


def _node_seal_rule4_dossier(state: AuditGraphState) -> AuditGraphState:
    t0 = time.perf_counter()
    run_id = state["run_id"]
    findings = state.get("findings") or []
    mappings = state.get("clause_mappings") or {}
    manifest = dossier.build_dossier_manifest(
        {
            "target_url": state.get("target_url", ""),
            "execution_mode": state.get("execution_mode", "cached_verified_replay"),
            "findings": [f.model_dump() for f in findings],
            "clause_mappings": {k: v.model_dump() for k, v in mappings.items()},
            "external_bytes_sent": int(state.get("external_bytes_sent") or 0),
        }
    )
    signed = dossier.sign_dossier(manifest)
    dossier.persist_dossier(run_id, signed)
    ms = int((time.perf_counter() - t0) * 1000)
    trace.emit(
        run_id,
        "seal_rule4_dossier",
        "done",
        ms=ms,
        certificate_eligible=signed.certificate_eligible,
        sha256=signed.sha256,
    )
    return {"dossier": signed.model_dump()}


def build_audit_graph():
    """Compile the end-to-end LangGraph audit orchestrator."""
    graph = StateGraph(AuditGraphState)
    graph.add_node("validate_target", _node_validate_target)
    graph.add_node("walk_and_probe_funnel", _node_walk_and_probe_funnel)
    graph.add_node("map_ccpa_clauses", _node_map_ccpa_clauses)
    graph.add_node("generate_remediation_diffs", _node_generate_remediation_diffs)
    graph.add_node("seal_rule4_dossier", _node_seal_rule4_dossier)

    graph.add_edge(START, "validate_target")
    graph.add_conditional_edges(
        "validate_target",
        _route_after_validate,
        {"end": END, "walk_and_probe_funnel": "walk_and_probe_funnel"},
    )
    graph.add_conditional_edges(
        "walk_and_probe_funnel",
        _route_after_probes,
        {
            "seal_rule4_dossier": "seal_rule4_dossier",
            "map_ccpa_clauses": "map_ccpa_clauses",
        },
    )
    graph.add_edge("map_ccpa_clauses", "generate_remediation_diffs")
    graph.add_edge("generate_remediation_diffs", "seal_rule4_dossier")
    graph.add_edge("seal_rule4_dossier", END)
    return graph.compile()


def _serialize_state(state: AuditGraphState, status: str) -> dict[str, Any]:
    return {
        "run_id": state.get("run_id"),
        "status": status,
        "target_url": state.get("target_url"),
        "preset": state.get("preset"),
        "privacy_mode": state.get("privacy_mode", False),
        "execution_mode": state.get("execution_mode"),
        "steps": [s.model_dump() for s in (state.get("steps") or [])],
        "findings": [f.model_dump() for f in (state.get("findings") or [])],
        "clause_mappings": {
            k: v.model_dump() for k, v in (state.get("clause_mappings") or {}).items()
        },
        "patches": {k: v.model_dump() for k, v in (state.get("patches") or {}).items()},
        "external_bytes_sent": int(state.get("external_bytes_sent") or 0),
        "dossier": state.get("dossier"),
        "error": state.get("error"),
    }


async def execute_audit_run(run_id: str, req: AuditRunRequest, target_url: str) -> AuditGraphState:
    """Execute the LangGraph pipeline for a prepared run and persist its final state."""
    compiled = build_audit_graph()
    initial: AuditGraphState = {
        "run_id": run_id,
        "target_url": target_url,
        "preset": req.preset,
        "privacy_mode": req.privacy_mode,
        "steps": [],
        "findings": [],
        "clause_mappings": {},
        "patches": {},
        "external_bytes_sent": 0,
        "dossier": None,
        "error": None,
    }
    try:
        final_state = await compiled.ainvoke(initial)
        status = "failed" if final_state.get("error") else "completed"
        with _RUN_LOCK:
            _RUN_STORE[run_id] = _serialize_state(final_state, status)
        trace.emit(run_id, "run_completed", status, ms=0)
        return final_state
    except Exception as exc:
        with _RUN_LOCK:
            _RUN_STORE[run_id] = {
                **_serialize_state(initial, "failed"),
                "error": str(exc),
            }
        trace.emit(run_id, "run_completed", "failed", ms=0, error=str(exc))
        return initial
    finally:
        trace.close(run_id)


def create_audit_run(req: AuditRunRequest) -> tuple[str, str]:
    """Validate request target, open SSE trace bus, and register run in store."""
    target_url = resolve_target_url(req)
    sandbox_base = os.environ.get("SANDBOX_BASE_URL", "http://127.0.0.1:3000")
    safe_url = validate_audit_url(target_url, sandbox_base)

    run_id = uuid.uuid4().hex[:12]
    trace.open_run(run_id)
    with _RUN_LOCK:
        _RUN_STORE[run_id] = {
            "run_id": run_id,
            "status": "running",
            "target_url": safe_url,
            "preset": req.preset,
            "privacy_mode": req.privacy_mode,
            "execution_mode": None,
            "steps": [],
            "findings": [],
            "clause_mappings": {},
            "patches": {},
            "dossier": None,
            "error": None,
        }
    return run_id, safe_url


def schedule_audit_run(req: AuditRunRequest) -> tuple[str, str, asyncio.Task[AuditGraphState]]:
    """Register a run and start its LangGraph execution as a background asyncio task."""
    run_id, safe_url = create_audit_run(req)
    task = asyncio.create_task(execute_audit_run(run_id, req, safe_url))
    return run_id, safe_url, task


def get_run_record(run_id: str) -> dict[str, Any] | None:
    """Return the serialized run state from memory or None when unknown."""
    with _RUN_LOCK:
        record = _RUN_STORE.get(run_id)
        return dict(record) if record is not None else None
