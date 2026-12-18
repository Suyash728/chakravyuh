"""FastAPI application for Chakravyuh compliance auditing."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
load_dotenv(Path(__file__).resolve().parents[2] / ".env.local")
load_dotenv()

from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse, StreamingResponse  # noqa: E402
from slowapi.errors import RateLimitExceeded  # noqa: E402
from starlette.exceptions import HTTPException as StarletteHTTPException  # noqa: E402

from app.agents.graph import get_run_record, schedule_audit_run  # noqa: E402
from app.envelope import fail, ok  # noqa: E402
from app.limits import limiter, rate_limit  # noqa: E402
from app.schemas_audit import AuditRunRequest, load_ccpa_rules  # noqa: E402
from app.services import trace  # noqa: E402
from app.services.browser_runner import current_rss_mb  # noqa: E402
from app.services.url_guard import SSRFBlockedError  # noqa: E402

__all__ = ["app", "limiter"]

_BACKGROUND_TASKS: set[asyncio.Task] = set()


def _cors_origins() -> list[str]:
    raw = os.environ.get("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    return [origin.strip() for origin in raw.split(",") if origin.strip() and origin.strip() != "*"]


app = FastAPI(title="chakravyuh-api", version="0.1.0")
app.state.limiter = limiter
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_methods=["GET", "POST"],
    allow_headers=["content-type", "authorization"],
)

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "DENY",
    "Content-Security-Policy": "frame-ancestors 'none'",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Attach baseline security headers to every HTTP response."""
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response


@app.exception_handler(RequestValidationError)
async def on_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    where = ".".join(str(p) for p in first.get("loc", ()) if p != "body")
    msg = f"invalid request: {where}: {first.get('msg', 'validation error')}".strip()
    return JSONResponse(status_code=422, content=fail(msg))


@app.exception_handler(RateLimitExceeded)
async def on_rate_limit(_: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(status_code=429, content=fail(f"rate limit exceeded: {exc.detail}"))


@app.exception_handler(StarletteHTTPException)
async def on_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    headers = getattr(exc, "headers", None)
    return JSONResponse(status_code=exc.status_code, content=fail(str(exc.detail)), headers=headers)


@app.get("/api/health")
def health():
    """Return service readiness envelope with RSS and browser execution mode."""
    ws = os.environ.get("PLAYWRIGHT_WS_ENDPOINT", "").strip()
    return ok(
        {
            "status": "ok",
            "service": "chakravyuh-api",
            "rss_mb": round(current_rss_mb(), 2),
            "browser_mode": "cdp" if ws else "local_lean",
        }
    )


@app.get("/api/rules")
def rules_catalog():
    """Return the 13 CCPA Annexure-1 dark-pattern clauses and Rule 4(15) metadata."""
    return ok(
        {
            "mandate_effective_date": "2027-01-01",
            "regulation": "Consumer Protection (E-Commerce) Amendment Rules, 2026 - Rule 4(15)",
            "clauses": load_ccpa_rules(),
        }
    )


@app.post("/api/runs")
@limiter.limit(rate_limit)
async def start_run(request: Request, payload: AuditRunRequest):
    """Launch a new behavioral checkout audit run and return its run_id."""
    try:
        run_id, safe_url, task = schedule_audit_run(payload)
    except SSRFBlockedError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _BACKGROUND_TASKS.add(task)
    task.add_done_callback(_BACKGROUND_TASKS.discard)
    return ok(
        {
            "run_id": run_id,
            "status": "running",
            "target_url": safe_url,
            "preset": payload.preset,
        }
    )


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    """Fetch current or completed state for a checkout audit run."""
    record = get_run_record(run_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"run not found: {run_id}")
    return ok(record)


@app.get("/api/runs/{run_id}/events")
async def stream_run_events(run_id: str):
    """Stream real-time LangGraph and probe telemetry over SSE."""
    if get_run_record(run_id) is None:
        raise HTTPException(status_code=404, detail=f"run not found: {run_id}")

    async def event_stream():
        for past in trace.events(run_id):
            yield f"event: trace\ndata: {json.dumps(past, default=str)}\n\n"
        while True:
            ev = await asyncio.to_thread(trace.next_event, run_id, 5.0)
            if trace.is_done(ev):
                yield "event: end\ndata: {}\n\n"
                break
            if ev is None:
                yield ": keepalive\n\n"
                continue
            yield f"event: trace\ndata: {json.dumps(ev, default=str)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
