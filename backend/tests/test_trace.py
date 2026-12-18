"""Tests for the per-run SSE trace bus."""

from app.services import trace


def test_trace_lifecycle_open_emit_close():
    trace.open_run("r1")
    trace.emit("r1", "validate_target", "done", tier_used=None, ms=4, target="sandbox")
    evs = trace.events("r1")
    assert len(evs) == 1
    assert evs[0]["node"] == "validate_target"
    assert evs[0]["ms"] == 4

    first = trace.next_event("r1", timeout=0.1)
    assert first["status"] == "done"

    trace.close("r1")
    sentinel = trace.next_event("r1", timeout=0.1)
    assert trace.is_done(sentinel)


def test_trace_unknown_run_returns_done():
    sentinel = trace.next_event("missing-run", timeout=0.05)
    assert trace.is_done(sentinel)
    assert trace.events("missing-run") == []
