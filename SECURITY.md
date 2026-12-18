# Security

## Reporting
Found a vulnerability? Please open a private security advisory on GitHub (Security -> Advisories -> Report a vulnerability) instead of a public issue.

## Measures in Place

| Area | Measure | Where |
|---|---|---|
| Secrets | Keys live only in `.env` / `.env.local` (gitignored) and host secret stores; `.env.example` lists variable names only | `.gitignore`, `.env.example` |
| Secrets in git | `gitleaks` scan in security workflow | `.github/workflows/ci-extra.yml` |
| Client exposure | Only `NEXT_PUBLIC_API_URL` reaches the browser; no secret keys use `NEXT_PUBLIC_*` | `frontend/` |
| CORS | Allowed origins read from `CORS_ORIGINS`; wildcard `*` stripped | `backend/app/main.py` |
| Rate limiting | Per-IP rate limits on API endpoints (`429` JSON envelope) | `backend/app/limits.py`, `backend/app/main.py` |
| Security headers | `nosniff`, `Referrer-Policy`, `X-Frame-Options: DENY`, `Permissions-Policy`, `Content-Security-Policy` | `backend/app/main.py`, `frontend/next.config.mjs` |
| Privacy mode | `PRIVACY_MODE=1` routes all LLM calls strictly to local vLLM (`http://localhost:8001/v1`) | `backend/app/services/llm.py` |
| Dependency & static analysis | `ruff`, `bandit`, `pip-audit`, `eslint` (`jsx-a11y/strict`), `npm audit` | `scripts/ci-local.sh`, `.github/workflows/` |

## Threat Model & Mitigations

| Threat | Mitigation | Where |
|---|---|---|
| SSRF via custom audit URL | DNS-resolved IP check blocking `127.0.0.0/8` (except exact `SANDBOX_BASE_URL` `/sandbox/` prefix), `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.169.254`, and `file://` | `backend/app/services/url_guard.py` (planned) |
| Indirect prompt injection from audited storefront DOM | Untrusted DOM text isolated inside `<untrusted_dom_text>` delimiters; deterministic probes own pass/fail verdicts so injected DOM instructions cannot suppress violations | `backend/app/services/probes.py`, `backend/app/services/ccpa_mapper.py` (planned) |
| Container memory exhaustion (512 MB DoS) | `asyncio.Semaphore(1)` browser concurrency limit, 12 s step timeout, blocked media/tracker routes, `430` MB RSS guard, and `finally:` subprocess teardown | `backend/app/services/browser_runner.py` (planned) |
| Audit dossier tampering | Canonical JSON serialization (`sort_keys=True, separators=(",", ":")`) + SHA-256 verification endpoint (`POST /api/dossiers/verify`) | `backend/app/services/dossier.py` (planned) |
| XSS in studio UI | React escaping, no `dangerouslySetInnerHTML`, strict CSP (`object-src 'none'`, `frame-ancestors 'none'`) | `frontend/next.config.mjs` |
