#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [[ -z "${JULIA_EXECUTABLE:-}" ]]; then
  JULIA_EXECUTABLE="$(command -v julia || true)"
fi
if [[ -z "$JULIA_EXECUTABLE" && -x "$HOME/.juliaup/bin/julia" ]]; then
  JULIA_EXECUTABLE="$HOME/.juliaup/bin/julia"
fi
if [[ -z "$JULIA_EXECUTABLE" || ! -x "$JULIA_EXECUTABLE" ]]; then
  printf 'Set JULIA_EXECUTABLE or put julia on PATH.\n' >&2
  exit 2
fi
PYTHON_JL="${PYTHON_JL:-$PROJECT_ROOT/.venv/bin/python-jl}"
export PATH="$(dirname "$JULIA_EXECUTABLE"):$PATH"
export JULIA_EXECUTABLE
export JULIA_PROJECT="$PROJECT_ROOT/fundamental/worm/vendor/julia"
exec "$PYTHON_JL" "$PROJECT_ROOT/fundamental/worm/run_baseline.py" "$@"
