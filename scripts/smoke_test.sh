#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

echo "==> Checking status (--mode sim)"
PYTHONPATH="$ROOT_DIR/src" "$PYTHON_BIN" -m rapidprototyper.cli status --mode sim

echo "==> Running workflow (--mode sim)"
PYTHONPATH="$ROOT_DIR/src" "$PYTHON_BIN" -m rapidprototyper.cli run --mode sim

echo "==> Verifying hardware safety gate blocks without --confirm"
if PYTHONPATH="$ROOT_DIR/src" "$PYTHON_BIN" -m rapidprototyper.cli run --mode hardware; then
  echo "ERROR: expected safety gate to block unconfirmed hardware run" >&2
  exit 1
fi

echo "All smoke tests passed."
