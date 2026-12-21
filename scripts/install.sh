#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if command -v pixi >/dev/null 2>&1 && [ "${USE_VENV:-0}" != "1" ]; then
  echo "==> Installing RapidPrototyper via Pixi (pixi.toml)"
  pixi install
  echo "Installed with Pixi. Run: pixi run smoke-test  |  pixi run serve"
  exit 0
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
if [ ! -d ".venv" ]; then
  "$PYTHON_BIN" -m venv .venv
fi

.venv/bin/pip install --upgrade pip >/dev/null
.venv/bin/pip install -e .
echo "Installed rapidprototyper into .venv. Activate with: source .venv/bin/activate"
