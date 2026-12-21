"""Compact JSON CLI for RapidPrototyper (tuned for Qwen 3.8 27B / PPLX 27B).

Every command emits bounded (<450-token), deterministic JSON so local 27B
agents on Dell Pro Precision GB10 can orchestrate parametric CAD, 5-point DFM
auto-repair, local slicing, safety-gated Bambu Lab P2S LAN dispatch, fault
monitoring, conversational voice updates, and the mobile 3D PWA studio.
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from rapidprototyper.core import (
    build_script,
    converse_and_build,
    dispatch_print,
    execute_workflow,
    generate_part,
    get_status,
    run_auto_repair,
    run_dfm_check,
    run_slice,
    watch_print,
)
from rapidprototyper.parts import list_parts
from rapidprototyper.webapp import serve_studio


def _add_param_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--length-mm", type=float, default=None)
    parser.add_argument("--width-mm", type=float, default=None)
    parser.add_argument("--height-mm", type=float, default=None)
    parser.add_argument("--wall-mm", type=float, default=None)
    parser.add_argument("--clearance-mm", type=float, default=None)
    parser.add_argument("--sfp-bays", type=int, default=None)
    parser.add_argument("--sc-bays", type=int, default=None)
    parser.add_argument("--tilt-deg", type=float, default=None)
    parser.add_argument("--fillet-mm", type=float, default=None)
    parser.add_argument("--mount-hole-mm", type=float, default=None)
    parser.add_argument("--clamp-tabs", type=int, default=None)
    parser.add_argument("--grip-teeth", type=int, default=None)


def _extract_overrides(args: argparse.Namespace) -> dict[str, Any]:
    keys = (
        "length_mm",
        "width_mm",
        "height_mm",
        "wall_mm",
        "clearance_mm",
        "sfp_bays",
        "sc_bays",
        "tilt_deg",
        "fillet_mm",
        "mount_hole_mm",
        "clamp_tabs",
        "grip_teeth",
    )
    return {k: getattr(args, k) for k in keys if getattr(args, k, None) is not None}


def build_parser() -> argparse.ArgumentParser:
    """Construct the top-level ``rapidproto`` argument parser."""
    parser = argparse.ArgumentParser(
        prog="rapidproto",
        description=(
            "Voice-driven, air-gapped parametric CAD, DFM auto-repair, mobile 3D studio, "
            "and LAN Bambu Lab P2S orchestration on Dell Pro Precision GB10."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # status
    p_status = sub.add_parser("status", help="Inspect CAD, slicer, voice, and Bambu P2S readiness.")
    p_status.add_argument("--mode", choices=("sim", "hardware"), default="sim")

    # generate
    p_gen = sub.add_parser("generate", help="Generate watertight STL/STEP/OBJ/SVG for a parametric part.")
    p_gen.add_argument("--part", choices=list_parts(), default="datacenter_taskboard")
    p_gen.add_argument("--preset", choices=("nominal", "defect"), default="nominal")
    p_gen.add_argument("--cad-kernel", choices=("auto", "builtin", "build123d"), default="auto")
    p_gen.add_argument("--out-dir", default="outputs")
    p_gen.add_argument("--stem", default=None)
    _add_param_flags(p_gen)

    # build <script.py>
    p_build = sub.add_parser("build", help="Execute a user/LLM-authored parametric Python CAD script.")
    p_build.add_argument("script", help="Path to parametric Python script defining build(params).")
    p_build.add_argument("--params", default="{}", help="Optional JSON dictionary of parameters.")
    p_build.add_argument("--out-dir", default="outputs")

    # dfm-check <stl>
    p_dfm = sub.add_parser("dfm-check", help="Run 5-point deterministic FDM DFM inspection on an STL.")
    p_dfm.add_argument("stl", help="Path to binary or ASCII .stl file.")
    p_dfm.add_argument("--params", default="{}", help="Optional JSON overrides (e.g. clearance_mm).")
    p_dfm.add_argument("--nozzle-mm", type=float, default=0.4)

    # auto-repair
    p_rep = sub.add_parser("auto-repair", help="Run closed-loop v1 (DFM fail) -> v2 (5/5 pass) auto-repair.")
    p_rep.add_argument("--part", choices=list_parts(), default="datacenter_taskboard")
    p_rep.add_argument("--preset", choices=("defect", "nominal"), default="defect")
    p_rep.add_argument("--cad-kernel", choices=("auto", "builtin", "build123d"), default="auto")
    p_rep.add_argument("--out-dir", default="outputs")
    _add_param_flags(p_rep)

    # slice <stl>
    p_slice = sub.add_parser("slice", help="Slice a watertight STL locally for Bambu Lab P2S.")
    p_slice.add_argument("stl", help="Path to watertight .stl file.")
    p_slice.add_argument("--layer-height", type=float, default=0.20)
    p_slice.add_argument("--infill", type=float, default=0.20)
    p_slice.add_argument("--walls", type=int, default=3)
    p_slice.add_argument("--material", choices=("PLA", "PETG", "ABS"), default="PLA")
    p_slice.add_argument("--slicer", choices=("auto", "builtin", "orca", "prusa"), default="auto")
    p_slice.add_argument("--out-dir", default=None)

    # dispatch <artifact>
    p_disp = sub.add_parser("dispatch", help="Dispatch sliced .gcode.3mf to Bambu Lab P2S (--confirm for hardware).")
    p_disp.add_argument("artifact", help="Path to sliced .gcode.3mf artifact.")
    p_disp.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    p_disp.add_argument("--confirm", action="store_true", help="Mandatory confirmation for --mode hardware.")
    p_disp.add_argument("--out-dir", default="outputs")

    # watch
    p_watch = sub.add_parser("watch", help="Monitor Bambu Lab P2S telemetry with autonomous fault pause.")
    p_watch.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    p_watch.add_argument(
        "--inject-fault",
        choices=("none", "thermal-drift", "extrusion-stall"),
        default="none",
    )
    p_watch.add_argument("--cycles", type=int, default=5)
    p_watch.add_argument("--out-dir", default="outputs")

    # converse
    p_conv = sub.add_parser("converse", help="Parse a natural-language CAD/DFM instruction and rebuild.")
    p_conv.add_argument("prompt", help="Spoken or typed engineering instruction.")
    p_conv.add_argument("--part", choices=list_parts(), default="datacenter_taskboard")
    p_conv.add_argument("--out-dir", default="outputs")
    p_conv.add_argument("--speak", action="store_true", help="Play local offline TTS reply.")

    # serve
    p_serve = sub.add_parser("serve", help="Launch the air-gapped mobile-first 3D PWA Web Studio.")
    p_serve.add_argument("--host", default="0.0.0.0")
    p_serve.add_argument("--port", type=int, default=8080)
    p_serve.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    p_serve.add_argument("--out-dir", default="outputs")

    # run (full end-to-end flagship demo)
    p_run = sub.add_parser("run", help="Run full end-to-end taskboard repair, slice, and dispatch workflow.")
    p_run.add_argument("--mode", choices=("sim", "hardware"), default="sim")
    p_run.add_argument("--confirm", action="store_true", help="Mandatory confirmation for --mode hardware.")
    p_run.add_argument("--out-dir", default="outputs")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint emitting compact, deterministic JSON."""
    args = build_parser().parse_args(argv)

    if args.command == "serve":
        serve_studio(host=args.host, port=args.port, out_dir=args.out_dir, mode=args.mode)
        return 0

    if args.command == "status":
        result = get_status(mode=args.mode)
    elif args.command == "generate":
        result = generate_part(
            part=args.part,
            overrides=_extract_overrides(args),
            preset=args.preset,
            cad_kernel=args.cad_kernel,
            out_dir=args.out_dir,
            stem=args.stem,
        )
    elif args.command == "build":
        params = json.loads(args.params) if args.params else {}
        result = build_script(args.script, params=params, out_dir=args.out_dir)
    elif args.command == "dfm-check":
        params = json.loads(args.params) if args.params else {}
        result = run_dfm_check(args.stl, params=params, nozzle_mm=args.nozzle_mm)
    elif args.command == "auto-repair":
        result = run_auto_repair(
            part=args.part,
            overrides=_extract_overrides(args),
            preset=args.preset,
            out_dir=args.out_dir,
            cad_kernel=args.cad_kernel,
        )
    elif args.command == "slice":
        result = run_slice(
            stl_path=args.stl,
            out_dir=args.out_dir,
            layer_height_mm=args.layer_height,
            infill_ratio=args.infill,
            wall_loops=args.walls,
            material=args.material,
            slicer_engine=args.slicer,
        )
    elif args.command == "dispatch":
        result = dispatch_print(
            artifact_path=args.artifact,
            mode=args.mode,
            confirm=args.confirm,
            out_dir=args.out_dir,
        )
    elif args.command == "watch":
        result = watch_print(
            mode=args.mode,
            cycles=args.cycles,
            inject_fault=args.inject_fault,
            out_dir=args.out_dir,
        )
    elif args.command == "converse":
        result = converse_and_build(
            utterance=args.prompt,
            current_part=args.part,
            out_dir=args.out_dir,
            speak=args.speak,
        )
    else:
        result = execute_workflow(mode=args.mode, confirm=args.confirm, out_dir=args.out_dir)

    print(json.dumps(result.to_dict(), indent=2))
    return 0 if result.status in ("ok", "paused_on_fault") else 2


if __name__ == "__main__":
    raise SystemExit(main())
