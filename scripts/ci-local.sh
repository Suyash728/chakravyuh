#!/usr/bin/env bash
# Run local CI checks (full gate by default; --quick runs lint + unit tests only).
# Usage: bash scripts/ci-local.sh [--quick] [--no-e2e]
set -euo pipefail

QUICK=0
[[ " $* " == *" --quick "* ]] && QUICK=1

COV_MIN="${COV_MIN:-75}"
BANDIT_LEVEL="${BANDIT_LEVEL:--ll}"
NPM_AUDIT_LEVEL="${NPM_AUDIT_LEVEL:-high}"
RUN_E2E=1
[[ " $* " == *" --no-e2e "* || "$QUICK" -eq 1 ]] && RUN_E2E=0

ROOT=$(cd "$(dirname "$0")/.." && pwd)
step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }

cd "$ROOT/backend"
step "backend: uv sync --frozen"
uv sync --frozen
step "backend: ruff"
uv run ruff check .
uv run ruff format --check .

if (( QUICK )); then
  step "backend: pytest (quick unit tests)"
  uv run pytest -q -rs
else
  step "backend: pytest (cov >= ${COV_MIN}%)"
  uv run pytest -q -rs --cov=app --cov-report=term-missing --cov-fail-under="$COV_MIN"
  step "backend: bandit"
  uv run bandit -q -r app "$BANDIT_LEVEL"
  step "backend: pip-audit"
  uv run pip-audit
fi

cd "$ROOT/frontend"
if (( ! QUICK )) || [[ ! -d node_modules ]]; then
  step "frontend: npm ci"
  npm ci --no-audit --no-fund
fi
step "frontend: lint"
npm run lint
step "frontend: format"
npm run format:check
step "frontend: typecheck"
npm run typecheck
if (( QUICK )); then
  step "frontend: vitest (quick)"
  npm test
else
  step "frontend: vitest"
  npm run test:coverage
  step "frontend: npm audit (${NPM_AUDIT_LEVEL}+)"
  npm audit --audit-level="$NPM_AUDIT_LEVEL"
  step "frontend: build"
  npm run build
fi

if (( RUN_E2E )); then
  step "e2e: Playwright + axe (LLM_MOCK=1)"
  LLM_MOCK=1 npm run test:e2e
fi

cd "$ROOT"
if (( ! QUICK )); then
  if command -v gitleaks >/dev/null; then
    step "secrets: gitleaks"
    gitleaks git --no-banner .
  else
    step "secrets: gitleaks not installed locally (CI runs it); skipping"
  fi
fi

printf '\n\033[1;32mci-local: all checks passed\033[0m\n'
