#!/usr/bin/env bash
# Run the Slack AI Task Assistant locally with auto-reload.
# Requires a populated .env file (copy from .env.example first).
set -euo pipefail

if [ ! -f .env ]; then
  echo "No .env file found. Copy .env.example to .env and fill in credentials first." >&2
  exit 1
fi

export $(grep -v '^#' .env | xargs -d '\n' -I{} echo {}) >/dev/null 2>&1 || true

uvicorn src.main:app --reload --host 0.0.0.0 --port "${PORT:-8000}"
