"""LangGraph audit state definition and initial graph compiler stub."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class AuditGraphState(TypedDict, total=False):
    run_id: str
    target_url: str
    preset: Literal["deceptive", "compliant", "custom"]
    privacy_mode: bool
    execution_mode: Literal["cdp", "local_lean", "cached_verified_replay"]
    steps: list[dict[str, Any]]
    findings: list[dict[str, Any]]
    clause_mappings: dict[str, Any]
    patches: dict[str, Any]
    dossier: dict[str, Any] | None
    error: str | None


def _noop_node(state: AuditGraphState) -> AuditGraphState:
    return state


def build_audit_graph():
    """Compile the baseline audit workflow graph."""
    graph = StateGraph(AuditGraphState)
    graph.add_node("validate_target", _noop_node)
    graph.add_edge(START, "validate_target")
    graph.add_edge("validate_target", END)
    return graph.compile()
