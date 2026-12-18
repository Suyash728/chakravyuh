#!/usr/bin/env bash
# Run local dev servers; Ctrl-C stops them.
set -euo pipefail
cd "$(dirname "$0")/.."
trap 'kill 0' EXIT
(cd backend && uv run uvicorn app.main:app --port 8787 --reload) &
(cd frontend && npm run dev) &
wait
