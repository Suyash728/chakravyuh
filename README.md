# Chakravyuh

> Autonomous multi-step Playwright dark-pattern auditor and cryptographic India CCPA Rule 4(15) compliance engine.

[![CI](../../actions/workflows/ci.yml/badge.svg)](../../actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-0F5132.svg)](LICENSE)

**Live Endpoints (Local / Self-Hosted):** Studio (`http://localhost:3000`) · REST & SSE API (`http://localhost:8787/api/health`) · FastMCP Server (`http://localhost:8787/mcp`)

## Why Now: India CCPA Rule 4(15) Mandate (Effective 1 Jan 2027)
- **Statutory Deadline:** Notified via Gazette on 9 September 2026 under the *Consumer Protection (E-Commerce) Amendment Rules, 2026*, binding from **1 January 2027**.
- **Annual Self-Audit Obligation:** Every Indian e-commerce entity must audit all 13 CCPA Annexure-1 dark patterns across its checkout funnel and publicly display an accessible compliance certificate.
- **Why Manual Audits Fail:** Industry surveys report **94% dark-pattern prevalence** across major Indian platforms, and **21 of 26 platforms failed manual self-declarations** because stateful countdown resets, pre-checked insurance boxes, late platform fees, and multi-click cancellation loops only surface across live transitions.
- **Penalties:** False self-declarations or continued deceptive UX expose entities and officers to **Section 89 CPA penalties** (INR 10 Lakh – INR 50 Lakh).

## How Chakravyuh Compares

| Capability | Chakravyuh | Jagriti App | Pardarshi | DarkLens | DarkPattern-auditor |
|---|---|---|---|---|---|
| Autonomous Multi-Step Checkout Traversal | Yes | No (manual) | No (manual) | No (static VLM) | No (single DOM) |
| Live Reload Timer Reset Proof (`CCPA-01`) | Yes | No | No | No | No |
| Price Climb Ledger `Δ₹` (`CCPA-02` / `CCPA-08`) | Yes | No | No | Partial | No |
| Cancellation Click-Depth Asymmetry (`CCPA-05`) | Yes | No | No | No | No |
| Canonical JSON + SHA-256 Rule 4(15) Manifest | Yes | No | No | No | No |
| FastMCP `/mcp` Tooling & CI CLI Enforcement | Yes | No | No | No | No |

## Architecture (Probes-First, Zero-Hallucination Design)

```mermaid
flowchart LR
  UI[Next.js 16 Studio] -->|REST & SSE| API[FastAPI Engine]
  API --> GUARD[SSRF URL Guard]
  GUARD --> PW[Playwright Funnel Runner]
  PW --> PROBES[5 Deterministic Probes]
  PROBES -->|0 findings| DOSSIER[Canonical JSON + SHA-256 Signer]
  PROBES -->|findings confirmed| G[LangGraph Orchestrator]
  G --> R{3-Tier LLM Router}
  R -->|1| Groq[Groq openai/gpt-oss-120b]
  R -->|2 on 429/timeout| Gem[Gemini 3.5 Flash-Lite / 3.8 Flash]
  R -->|3 offline or Privacy Mode| V[vLLM Local GPU Qwen3-14B-NVFP4]
  R --> MAPPER[CCPA Clause + JSX Diff Mapper]
  MAPPER --> DOSSIER
  API --> MCP[FastMCP /mcp Server]
  CLI[scripts/chakravyuh_gate.py] -->|REST + Verify| API
```

Deterministic browser probes in [`backend/app/services/probes.py`](backend/app/services/probes.py) own every violation verdict before any LLM runs. On compliant storefronts with zero probe hits, the LangGraph pipeline skips all LLM nodes and seals the signed dossier in milliseconds.

## Container Efficiency (512 MB Target) & Security Engineering
- **Concurrency & Memory Guards:** `asyncio.Semaphore(1)` serializes headless Chromium launches, optional `PLAYWRIGHT_WS_ENDPOINT` offloads rendering to remote CDP, local headless launches apply lean memory flags (`--disable-dev-shm-usage --no-sandbox --js-flags=--max-old-space-size=192`), and a `MAX_RSS_MB=430` watchdog falls back to verified replay snapshots on cold spikes.
- **SSRF Protection:** [`backend/app/services/url_guard.py`](backend/app/services/url_guard.py) permits only `http://` / `https://` destinations and resolves DNS pre-navigation to block loopback, link-local metadata (`169.254.169.254`), private RFC1918 networks, and reserved IP ranges.
- **Prompt-Injection Isolation:** [`backend/app/services/ccpa_mapper.py`](backend/app/services/ccpa_mapper.py) isolates scraped DOM excerpts inside explicit `<untrusted_dom_text>` delimiters and validates clause IDs strictly against `CCPA-01..CCPA-13`. Storefront scripts cannot clear or override confirmed deterministic probe findings.
- **On-Premise Privacy Telemetry:** Setting `PRIVACY_MODE=1` (or toggling **Local Mode** in the studio header) hard-blocks external cloud fallbacks (`groq` / `gemini`), routes strictly to local `VLLM_BASE_URL`, records `external_bytes_sent: 0` in the signed manifest, and displays `Local GPU Privacy: 0 B External`.

## Quickstart (Local Studio, Privacy Mode, CI CLI & FastMCP)

```bash
cp .env.example backend/.env       # fill API keys; never commit .env files
cd backend && uv sync && uv run playwright install chromium && cd ..
cd frontend && npm ci && cd ..
bash scripts/dev.sh                # API :8787 + /mcp, Studio UI :3000
```

Run with **On-Premise Privacy Mode** (`0` outbound cloud bytes via local vLLM on `:8001`):
```bash
PRIVACY_MODE=1 bash scripts/dev.sh
```

Run the **CI Compliance CLI** in pull requests (exits `1` on violations or SHA-256 mismatch):
```bash
python3 scripts/chakravyuh_gate.py \
  --api http://localhost:8787 \
  --target http://127.0.0.1:3000/sandbox/compliant \
  --out dossier.json
```

Connect an IDE or coding agent via **FastMCP** (`http://localhost:8787/mcp`):
```bash
claude mcp add --transport http chakravyuh http://localhost:8787/mcp
```
```json
{
  "mcpServers": {
    "chakravyuh": {
      "url": "http://localhost:8787/mcp",
      "tools": ["audit_checkout_funnel", "verify_rule4_dossier", "list_ccpa_rule4_clauses"]
    }
  }
}
```

## Environment Variables
- **Backend:** `GROQ_API_KEY`, `GROQ_MODEL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_PREMIUM_MODEL`, `VLLM_BASE_URL`, `VLLM_MODEL`, `PRIVACY_MODE`, `LLM_MOCK`, `LLM_CACHE_TTL`, `CORS_ORIGINS`, `SANDBOX_BASE_URL`, `PLAYWRIGHT_WS_ENDPOINT`, `MAX_RSS_MB`, `RATE_LIMIT`, `MAX_INPUT_CHARS`
- **Frontend:** `NEXT_PUBLIC_API_URL`

## Quality & Verification Evidence
Every figure below is reproduced locally via `bash scripts/ci-local.sh` and `bash scripts/lighthouse.sh`:

| Check | Tool | Observed Result |
|---|---|---|
| CI Pipeline (lint, types, tests, build) | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Pull-request automated check |
| Backend lint & tests (`COV_MIN=75%`) | `ruff` + `pytest --cov` | **48 passed**, **85.73%** total line coverage |
| Frontend lint, format, types & unit tests | `eslint` (`jsx-a11y/strict`), `prettier`, `tsc`, `vitest` | **5 passed** (`2` test files), `0` lint/type errors |
| Browser & accessibility audit | Playwright + `@axe-core/playwright` | **4 passed**, **0 WCAG 2.2 AA violations** |
| Static security & secret scan | `bandit`, `pip-audit`, `npm audit`, `gitleaks` | **0 vulnerabilities**, **0 leaked secrets** (`20` commits scanned) |
| Production Lighthouse audit (`next start`) | `lighthouse` (`scripts/lighthouse.sh`) | Performance **`100`**, Accessibility **`100`**, Best Practices **`96`** |
| Concurrency & verification benchmarks | `Semaphore(1)` + `POST /api/dossiers/verify` | RSS **`150.72 MB`** (`local_lean`), p95 verify **`0.84 ms`** (median `0.68 ms`), **`0`** zombie Chromium processes |

## Open-Source, API & Regulatory Acknowledgements
- **Frameworks & Tooling:** FastAPI, Next.js, React, Playwright, LangGraph, FastMCP, Pydantic, Tailwind CSS, Vitest, Ruff, Bandit, Axe-core, and Gitleaks.
- **Model Providers & Weights:** Groq API (`openai/gpt-oss-120b`), Google Gemini API (`gemini-3.5-flash-lite` and `gemini-3.8-flash`), and local Qwen3 weights (`nvidia/Qwen3-14B-NVFP4` served via vLLM).
- **Public Regulatory Texts:** Central Consumer Protection Authority (CCPA) *Guidelines for Prevention and Regulation of Dark Patterns, 2023* (Annexure-1 Clauses 1–13) and the *Consumer Protection (E-Commerce) Amendment Rules, 2026* (Rule 4(15)).
- **Synthetic Test Storefronts:** `/sandbox/deceptive` and `/sandbox/compliant` (*FlyKart India*) are synthetic in-repo checkout storefronts created specifically for deterministic dark-pattern regression testing and verification.
