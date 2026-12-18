# Chakravyuh

> Autonomous Playwright checkout dark-pattern auditor and India CCPA Rule 4(15) compliance engine.

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)

```mermaid
flowchart LR
  UI[Next.js 16 Studio] -->|REST & SSE| API[FastAPI Engine]
  API --> PW[Playwright Funnel Runner]
  API --> G[LangGraph Orchestrator]
  G --> R{3-Tier LLM Router}
  R -->|1| Groq[Groq gpt-oss-120b]
  R -->|2 on 429/timeout| Gem[Gemini Flash-Lite / Flash]
  R -->|3 offline / Privacy Mode| V[vLLM local GPU]
  API --> MCP[FastMCP /mcp Server]
```

## Quickstart
```bash
cp .env.example backend/.env       # fill API keys; never commit .env files
cd backend && uv sync && uv run playwright install chromium && cd ..
cd frontend && npm ci && cd ..
bash scripts/dev.sh                # API :8787, Studio UI :3000
bash scripts/ci-local.sh           # local CI gate (lint, types, tests, coverage, build)
```

## Environment Variables
- **Backend:** `GROQ_API_KEY`, `GROQ_MODEL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_PREMIUM_MODEL`, `VLLM_BASE_URL`, `VLLM_MODEL`, `PRIVACY_MODE`, `LLM_MOCK`, `LLM_CACHE_TTL`, `CORS_ORIGINS`, `SANDBOX_BASE_URL`, `PLAYWRIGHT_WS_ENDPOINT`, `MAX_RSS_MB`, `RATE_LIMIT`, `MAX_INPUT_CHARS`
- **Frontend:** `NEXT_PUBLIC_API_URL`

## Quality & Verification
Every figure is reproduced locally via `bash scripts/ci-local.sh`:

| Check | Tool | Target |
|---|---|---|
| CI (lint, types, tests, build) | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Pull requests to `main` |
| Backend lint & tests (`COV_MIN=75%`) | `ruff` + `pytest --cov` | `backend/tests/` |
| Frontend lint, types & unit tests | `eslint` (`jsx-a11y/strict`), `prettier`, `tsc`, `vitest` | `frontend/src/` |
| Browser & accessibility audit | Playwright + `@axe-core/playwright` | `frontend/e2e/` |
| Static security & secret scan | `bandit`, `pip-audit`, `npm audit`, `gitleaks` | `.github/workflows/ci-extra.yml` |
| Production Lighthouse audit (`next start`) | `lighthouse` (`scripts/lighthouse.sh`) | Performance `100`, Accessibility `100`, Best Practices `96` |
| Concurrency & verification benchmarks | `Semaphore(1)` + `/api/dossiers/verify` | RSS `150.72 MB` (`local_lean`), p95 verify `0.84 ms` (median `0.68 ms`), `0` zombie Chromium processes |
