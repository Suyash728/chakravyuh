"""Typed Pydantic v2 schemas and statutory rulebook loader for Chakravyuh audits."""

from __future__ import annotations

import json
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

_RULES_PATH = Path(__file__).resolve().parent / "data" / "ccpa_rules.json"


class ProbeType(StrEnum):
    """Deterministic behavioral probe categories mapped to CCPA dark patterns."""

    FALSE_URGENCY = "false_urgency"
    BASKET_SNEAKING = "basket_sneaking"
    DRIP_PRICING = "drip_pricing"
    INTERFACE_INTERFERENCE = "interface_interference"
    SUBSCRIPTION_TRAP = "subscription_trap"


class BoundingBox(BaseModel):
    """Viewport bounding box coordinates and DOM selector for an audited element."""

    x: float
    y: float
    width: float
    height: float
    selector: str = Field(min_length=1, max_length=500)


class StepCapture(BaseModel):
    """Captured state snapshot for a single step in a multi-step checkout funnel."""

    step_index: int = Field(ge=1)
    step_name: str = Field(min_length=1, max_length=120)
    url: str = Field(min_length=1, max_length=2048)
    screenshot_path: str | None = None
    total_inr: float | None = None
    timer_before_reload_sec: int | None = None
    timer_after_reload_sec: int | None = None
    addons: list[dict[str, Any]] = Field(default_factory=list)
    late_fees: list[dict[str, Any]] = Field(default_factory=list)
    cta_pair: dict[str, Any] | None = None
    cancellation_clicks: dict[str, int] | None = None
    dom_excerpt: str = Field(default="", max_length=4000)


class ProbeFinding(BaseModel):
    """Deterministic violation record produced by behavioral probes."""

    finding_id: str = Field(min_length=1, max_length=120)
    probe_type: ProbeType
    step_index: int = Field(ge=1)
    step_name: str = Field(min_length=1, max_length=120)
    severity: Literal["critical", "high", "medium"]
    title: str = Field(min_length=1, max_length=240)
    raw_telemetry: dict[str, Any]
    dom_excerpt: str = Field(max_length=1200)
    bbox: BoundingBox | None = None
    default_ccpa_clause_id: str = Field(min_length=1, max_length=32)


class CCPAClauseMapping(BaseModel):
    """Statutory CCPA Annexure-1 mapping attached to a confirmed probe finding."""

    finding_id: str = Field(min_length=1, max_length=120)
    clause_id: str = Field(pattern=r"^CCPA-(0[1-9]|1[0-3])$")
    clause_name: str = Field(min_length=1, max_length=120)
    rationale: str = Field(min_length=1, max_length=1200)
    penalty_reference: str = Field(min_length=1, max_length=240)
    tier_used: str = "fallback"
    external_bytes_sent: int = 0


class RemediationPatch(BaseModel):
    """Concise JSX/Tailwind remediation diff generated for a confirmed violation."""

    finding_id: str = Field(min_length=1, max_length=120)
    file_hint: str = Field(min_length=1, max_length=240)
    diff_unified: str = Field(min_length=1, max_length=4000)
    summary: str = Field(min_length=1, max_length=600)
    tier_used: str = "fallback"
    external_bytes_sent: int = 0


class SignedDossier(BaseModel):
    """Cryptographically sealed Rule 4(15) compliance manifest and SHA-256 digest."""

    schema_version: str = "1.0"
    regulation: str
    target_url: str = Field(min_length=1, max_length=2048)
    audited_at_utc: str = Field(min_length=1, max_length=64)
    execution_mode: str = Field(min_length=1, max_length=64)
    ccpa_13_matrix: list[dict[str, Any]]
    probe_logs: list[dict[str, Any]]
    certificate_eligible: bool
    external_bytes_sent: int = 0
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class AuditRunRequest(BaseModel):
    """Request body for starting a checkout compliance audit run."""

    target_url: str | None = Field(default=None, max_length=2048)
    preset: Literal["deceptive", "compliant", "custom"] = "deceptive"
    privacy_mode: bool = False


@cache
def load_ccpa_rules() -> list[dict[str, str]]:
    """Load the 13 CCPA Annexure-1 dark-pattern clauses from disk."""
    raw = json.loads(_RULES_PATH.read_text(encoding="utf-8"))
    return [dict(item) for item in raw]
