"""Per-run trace bus feeding SSE execution telemetry streams."""

from __future__ import annotations

import queue
import threading
import time
from typing import Any

_DONE = object()
_lock = threading.Lock()
_runs: dict[str, dict[str, Any]] = {}


def open_run(run_id: str) -> None:
    """Initialize trace queue and event log for a run."""
    with _lock:
        _runs[run_id] = {"q": queue.Queue(), "events": []}


def emit(
    run_id: str,
    node: str,
    status: str,
    tier_used: str | None = None,
    ms: int = 0,
    **extra: Any,
) -> None:
    """Append and enqueue a structured trace event for the given run."""
    ev = {
        "node": node,
        "status": status,
        "tier_used": tier_used,
        "ms": ms,
        "ts": time.time(),
        **extra,
    }
    run = _runs.get(run_id)
    if run is not None:
        run["events"].append(ev)
        run["q"].put(ev)


def close(run_id: str) -> None:
    """Signal stream completion for a run."""
    run = _runs.get(run_id)
    if run is not None:
        run["q"].put(_DONE)


def events(run_id: str) -> list[dict[str, Any]]:
    """Return a snapshot of recorded events for a run."""
    return list(_runs.get(run_id, {}).get("events", []))


def next_event(run_id: str, timeout: float = 15.0) -> Any:
    """Blocking pop returning an event dict, None on timeout, or completion sentinel."""
    run = _runs.get(run_id)
    if run is None:
        return _DONE
    try:
        return run["q"].get(timeout=timeout)
    except queue.Empty:
        return None


def is_done(ev: Any) -> bool:
    """Return True if the dequeued item is the stream completion sentinel."""
    return ev is _DONE
