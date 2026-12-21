#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/outputs/smoke}"
rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

PYTHON_BIN="${PYTHON_BIN:-$ROOT_DIR/.venv/bin/python}"
if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

run_cli() {
  PYTHONPATH="$ROOT_DIR/src" "$PYTHON_BIN" -m rapidprototyper.cli "$@"
}

echo "==> 1. Checking system readiness (--mode sim)"
run_cli status --mode sim

echo "==> 2. Generating 3xSFP+3xSC taskboard with intentional v1 defect (wall=0.9mm, clearance=0.05mm)"
run_cli generate --part datacenter_taskboard --preset defect --out-dir "$OUT_DIR"
test -s "$OUT_DIR/datacenter_taskboard_defect.stl"

echo "==> 3. Verifying 5-point DFM check catches intentional v1 defect"
if run_cli dfm-check "$OUT_DIR/datacenter_taskboard_defect.stl"; then
  echo "ERROR: expected v1 defect STL to fail DFM check" >&2
  exit 1
fi

echo "==> 4. Running closed-loop DFM auto-repair (v1 FAIL -> v2 5/5 PASS)"
run_cli auto-repair --part datacenter_taskboard --preset defect --out-dir "$OUT_DIR"
test -s "$OUT_DIR/datacenter_taskboard_v2_repaired.stl"

echo "==> 5. Verifying repaired v2 STL passes 5/5 DFM"
run_cli dfm-check "$OUT_DIR/datacenter_taskboard_v2_repaired.stl"

echo "==> 6. Slicing repaired v2 STL locally for Bambu Lab P2S"
run_cli slice "$OUT_DIR/datacenter_taskboard_v2_repaired.stl" --out-dir "$OUT_DIR"
test -s "$OUT_DIR/datacenter_taskboard_v2_repaired.gcode.3mf"

echo "==> 7. Verifying hardware --confirm safety gate blocks unconfirmed dispatch"
if run_cli dispatch "$OUT_DIR/datacenter_taskboard_v2_repaired.gcode.3mf" --mode hardware --out-dir "$OUT_DIR"; then
  echo "ERROR: expected safety gate to block unconfirmed --mode hardware dispatch" >&2
  exit 1
fi

echo "==> 8. Dispatching sliced .gcode.3mf to Bambu Lab P2S simulator (--mode sim)"
run_cli dispatch "$OUT_DIR/datacenter_taskboard_v2_repaired.gcode.3mf" --mode sim --out-dir "$OUT_DIR"

echo "==> 9. Simulating thermal-drift fault watch -> autonomous pause + QA report"
run_cli watch --mode sim --inject-fault thermal-drift --out-dir "$OUT_DIR"
test -s "$OUT_DIR/qa_report.md"

echo "==> 10. Verifying conversational voice intent rebuild"
run_cli converse "Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs" --out-dir "$OUT_DIR"

echo "All RapidPrototyper smoke tests passed (0 cloud credits)."
