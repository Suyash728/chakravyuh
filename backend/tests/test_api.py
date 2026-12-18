"""HTTP envelope, CORS, security header, and graph compilation smoke tests."""

from app.agents.graph import build_audit_graph
from app.limits import rate_limit


def test_health_returns_ok_envelope(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {
        "success": True,
        "data": {"status": "ok", "service": "chakravyuh-api"},
        "error": None,
    }


def test_unknown_route_returns_404_envelope(client):
    res = client.get("/api/nonexistent")
    assert res.status_code == 404
    body = res.json()
    assert body["success"] is False
    assert body["data"] is None
    assert body["error"]


def test_security_headers_present(client):
    headers = client.get("/api/health").headers
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in headers["content-security-policy"]
    assert "referrer-policy" in headers
    assert "permissions-policy" in headers


def test_cors_allows_and_blocks_origins(client):
    allowed = client.options(
        "/api/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"

    blocked = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in blocked.headers


def test_rate_limit_reads_env(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT", "15/minute")
    assert rate_limit() == "15/minute"


def test_baseline_audit_graph_compiles_and_invokes():
    compiled = build_audit_graph()
    out = compiled.invoke({"run_id": "run-1", "target_url": "https://example.com"})
    assert out["run_id"] == "run-1"
