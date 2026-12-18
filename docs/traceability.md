# Feature & Verification Traceability

Maps each Chakravyuh capability to its implementation modules and automated verification suites.

| Capability | Feature / Endpoint | Backend Tests | Frontend / E2E Tests | Status |
|---|---|---|---|---|
| API envelope, health, headers & LLM router | `GET /api/health`, `backend/app/envelope.py`, `backend/app/services/llm.py`, `backend/app/services/trace.py` | `backend/tests/test_api.py`, `backend/tests/test_llm.py`, `backend/tests/test_trace.py` | `frontend/e2e/health.spec.ts` | done |
| CCPA Annexure-1 & Rule 4(15) catalog | `GET /api/rules`, `backend/app/data/ccpa_rules.json`, `backend/app/schemas_audit.py` | `backend/tests/test_rules_catalog.py` | - | planned |
| Dual Indian checkout sandboxes | `/sandbox/deceptive`, `/sandbox/compliant` (`FlyKartCheckout.tsx`) | - | `frontend/e2e/sandboxes.spec.ts` | planned |
| Funnel traversal & memory-bounded Playwright runner | `backend/app/services/url_guard.py`, `backend/app/services/browser_runner.py` | `backend/tests/test_browser_runner.py` | - | planned |
| Deterministic behavioral probes | `backend/app/services/probes.py` (`price_ledger`, `timer_reload`, `prechecked_mutation`, `css_asymmetry`) | `backend/tests/test_probes.py` | - | planned |
| CCPA clause & JSX remediation mapping (SSE orchestrator) | `POST /api/runs`, `GET /api/runs/{run_id}/events`, `backend/app/agents/graph.py`, `backend/app/services/ccpa_mapper.py` | `backend/tests/test_audit_graph.py` | `frontend/src/tests/cockpit.test.tsx` | planned |
| Cryptographic Rule 4(15) dossier verification & FastMCP server | `GET /api/runs/{run_id}/dossier`, `POST /api/dossiers/verify`, `/mcp` (`backend/app/services/dossier.py`, `backend/app/mcp_server.py`) | `backend/tests/test_dossier_and_mcp.py` | `frontend/e2e/audit-flow.spec.ts` | planned |
| Studio cockpit accessibility (WCAG 2.2 AA) & Privacy Mode | `frontend/src/app/page.tsx`, `PRIVACY_MODE` | `backend/tests/test_llm.py` | `frontend/e2e/health.spec.ts`, `frontend/e2e/audit-flow.spec.ts` | in progress |
