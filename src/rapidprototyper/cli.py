"""Compact JSON CLI for RapidPrototyper (friendly to humans and local AI agents)."""

from __future__ import annotations

import argparse
import json
import sys

from rapidprototyper.core import execute_workflow, get_status


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="rapidproto",
        description="Voice-driven, air-gapped parametric CAD, DFM auto-repair, mobile 3D studio, and LAN Bambu Lab P2S orchestration on Dell Pro Precision GB10.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    status_p = sub.add_parser("status", help="Inspect backend readiness.")
    status_p.add_argument("--mode", choices=("sim", "hardware"), default="sim")

    run_p = sub.add_parser("run", help="Execute the primary workflow.")
    run_p.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    run_p.add_argument(
        "--confirm",
        action="store_true",
        help="Explicit confirmation required for mutating --mode hardware actions.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint emitting compact, deterministic JSON."""
    args = build_parser().parse_args(argv)
    if args.command == "status":
        result = get_status(mode=args.mode)
    else:
        result = execute_workflow(mode=args.mode, confirm=args.confirm)

    print(json.dumps(result.to_dict(), indent=2))
    return 0 if result.status == "ok" else 2


if __name__ == "__main__":
    raise SystemExit(main())
