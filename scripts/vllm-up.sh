#!/usr/bin/env bash
# Tier 3 local model control. Delegates to ~/AI/scripts/switch_model.sh when present.
# Usage: bash scripts/vllm-up.sh coding|ngram|vision|stop|status
set -euo pipefail
SWITCH="${AI_DIR:-$HOME/AI}/scripts/switch_model.sh"
if [[ -x "$SWITCH" ]]; then exec "$SWITCH" "${1:-status}"; fi
case "${1:-coding}" in
  coding|ngram) M=nvidia/Qwen3-14B-NVFP4 ;;
  vision)       M=Qwen3-VL-8B-Thinking-NVFP4 ;;
  *)            echo "usage: $0 coding|ngram|vision|stop|status"; exit 1 ;;
esac
echo "vllm serve $M --port 8001 --gpu-memory-utilization 0.80 --max-model-len 16384 --enable-auto-tool-choice --tool-call-parser hermes"
