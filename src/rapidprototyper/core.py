"""Core workflow orchestrator for RapidPrototyper.

Coordinates parametric CAD generation, 5-point STL DFM verification and
auto-repair, local Bambu Lab P2S slicing, conversational voice intent parsing,
and safety-gated LAN hardware / zero-hardware simulation dispatch.
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

from rapidprototyper.cad_engine import export_all_formats, has_build123d, run_user_script
from rapidprototyper.dfm import auto_repair_part, check_dfm
from rapidprototyper.drivers import hardware, sim
from rapidprototyper.parts import build_part, list_parts
from rapidprototyper.slicer import detect_external_slicer, slice_stl
from rapidprototyper.voice import detect_voice_backends, parse_part_intent, speak_local

Mode = Literal["sim", "hardware"]


@dataclass(frozen=True)
class RunResult:
    """Compact structured JSON outcome returned by every CLI command."""

    project: str
    command: str
    mode: Mode
    status: str
    summary: str
    metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Serialize the result into a JSON-compatible dictionary."""
        return asdict(self)


def get_status(mode: Mode = "sim") -> RunResult:
    """Inspect printer backend, CAD kernel, slicer, and local voice readiness."""
    driver = sim if mode == "sim" else hardware
    probe = driver.probe()
    ext_slicer = detect_external_slicer("auto")
    voice_info = detect_voice_backends()
    metrics = dict(probe["metrics"])
    metrics.update(
        {
            "cad_kernels": ["builtin", "build123d"] if has_build123d() else ["builtin"],
            "slicer": ext_slicer[0] if ext_slicer else "builtin-p2s",
            "asr": voice_info["asr_backend"],
            "tts": voice_info["tts_backend"],
            "parts_catalog": list_parts(),
            "cloud_credits_used": 0,
        }
    )
    return RunResult(
        project="rapidprototyper",
        command="status",
        mode=mode,
        status=probe["status"],
        summary=probe["summary"],
        metrics=metrics,
    )


def generate_part(
    part: str = "datacenter_taskboard",
    overrides: dict[str, Any] | None = None,
    preset: str = "nominal",
    cad_kernel: str = "auto",
    out_dir: str | Path = "outputs",
    stem: str | None = None,
) -> RunResult:
    """Generate watertight STL/STEP/OBJ/SVG for a parametric part and run DFM."""
    t0 = time.perf_counter()
    mesh, params = build_part(
        part=part,
        overrides=overrides,
        preset=preset,
        cad_kernel=cad_kernel,
        scratch_dir=Path(out_dir),
    )
    target_stem = stem or (f"{part}_{preset}" if preset != "nominal" else part)
    artifacts = export_all_formats(mesh, out_dir=out_dir, stem=target_stem, params=params)
    dfm = check_dfm(artifacts["stl"], params=params)
    # Stamp live DFM verdict into the blueprint SVG
    export_all_formats(
        mesh,
        out_dir=out_dir,
        stem=target_stem,
        params=params,
        dfm_summary=f"DFM {dfm.score} {'PASS' if dfm.passed else 'FAIL'}",
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    stats = mesh.stats()
    return RunResult(
        project="rapidprototyper",
        command="generate",
        mode="sim",
        status="ok",
        summary=(
            f"Built {part} ({stats['bbox_mm']['x_mm']}×{stats['bbox_mm']['y_mm']}×"
            f"{stats['bbox_mm']['z_mm']} mm, {stats['triangles']} tris, DFM {dfm.score})."
        ),
        metrics={
            "part": part,
            "preset": preset,
            "cad_kernel": mesh.metadata.get("cad_kernel", "builtin"),
            "watertight": stats["is_watertight"],
            "triangles": stats["triangles"],
            "volume_cm3": stats["volume_cm3"],
            "bbox_mm": stats["bbox_mm"]["size"],
            "dfm_score": dfm.score,
            "dfm_passed": dfm.passed,
            "fix_hints": [asdict(h) for h in dfm.fix_hints],
            "params": params,
            "artifacts": artifacts,
            "elapsed_ms": elapsed_ms,
            "cloud_credits_used": 0,
        },
    )


def build_script(
    script_path: str | Path,
    params: dict[str, Any] | None = None,
    out_dir: str | Path = "outputs",
) -> RunResult:
    """Execute a user/LLM-authored parametric Python script and run DFM check."""
    t0 = time.perf_counter()
    mesh, artifacts = run_user_script(script_path, params=params, out_dir=out_dir)
    dfm = check_dfm(artifacts["stl"], params=params)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    stats = mesh.stats()
    return RunResult(
        project="rapidprototyper",
        command="build",
        mode="sim",
        status="ok",
        summary=f"Built custom script {Path(script_path).name} ({stats['triangles']} tris, DFM {dfm.score}).",
        metrics={
            "script": str(script_path),
            "watertight": stats["is_watertight"],
            "triangles": stats["triangles"],
            "bbox_mm": stats["bbox_mm"]["size"],
            "dfm_score": dfm.score,
            "dfm_passed": dfm.passed,
            "artifacts": artifacts,
            "elapsed_ms": elapsed_ms,
            "cloud_credits_used": 0,
        },
    )


def run_dfm_check(
    stl_path: str | Path,
    params: dict[str, Any] | None = None,
    nozzle_mm: float = 0.4,
) -> RunResult:
    """Run the 5-point deterministic FDM DFM check on an STL file."""
    report = check_dfm(stl_path, params=params, nozzle_mm=nozzle_mm)
    compact_checks = [
        {"name": c.name, "passed": c.passed, "measured": c.measured}
        for c in report.checks
    ]
    return RunResult(
        project="rapidprototyper",
        command="dfm-check",
        mode="sim",
        status="ok" if report.passed else "dfm_failed",
        summary=(
            f"DFM {report.score} {'PASS' if report.passed else 'FAIL'} on {Path(stl_path).name} "
            f"(min_wall={report.metrics['measured_min_wall_mm']} mm, overhang={report.metrics['overhang_ratio_pct']}%)."
        ),
        metrics={
            "stl_path": report.stl_path,
            "part": report.part,
            "score": report.score,
            "passed": report.passed,
            "checks": compact_checks,
            "fix_hints": [asdict(h) for h in report.fix_hints],
            "metrics": report.metrics,
            "cloud_credits_used": 0,
        },
    )


def run_auto_repair(
    part: str = "datacenter_taskboard",
    overrides: dict[str, Any] | None = None,
    preset: str = "defect",
    out_dir: str | Path = "outputs",
    cad_kernel: str = "auto",
) -> RunResult:
    """Run closed-loop v1 (DFM fail) -> v2 (5/5 DFM pass) deterministic repair."""
    t0 = time.perf_counter()
    res = auto_repair_part(
        part=part,
        overrides=overrides,
        preset=preset,
        out_dir=out_dir,
        cad_kernel=cad_kernel,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    return RunResult(
        project="rapidprototyper",
        command="auto-repair",
        mode="sim",
        status=res["status"],
        summary=(
            f"Closed-loop DFM auto-repair on {part}: "
            f"v1 ({res['v1_score']}) -> v2 ({res['v2_score']}) with {len(res['repairs_applied'])} fixes."
        ),
        metrics={
            "part": part,
            "v1_score": res["v1_score"],
            "v2_score": res["v2_score"],
            "repairs_applied": res["repairs_applied"],
            "v1_stl": res["v1_artifacts"]["stl"],
            "v2_stl": res["v2_artifacts"]["stl"],
            "v2_svg": res["v2_artifacts"]["svg"],
            "v2_params": res["v2_params"],
            "elapsed_ms": elapsed_ms,
            "cloud_credits_used": 0,
        },
    )


def run_slice(
    stl_path: str | Path,
    out_dir: str | Path | None = None,
    layer_height_mm: float = 0.20,
    infill_ratio: float = 0.20,
    wall_loops: int = 3,
    material: str = "PLA",
    slicer_engine: str = "auto",
) -> RunResult:
    """Slice a watertight STL for Bambu Lab P2S locally."""
    manifest = slice_stl(
        stl_path=stl_path,
        out_dir=out_dir,
        layer_height_mm=layer_height_mm,
        infill_ratio=infill_ratio,
        wall_loops=wall_loops,
        material=material,
        slicer_engine=slicer_engine,
    )
    return RunResult(
        project="rapidprototyper",
        command="slice",
        mode="sim",
        status="ok",
        summary=(
            f"Sliced {Path(stl_path).name} via {manifest.slicer_engine}: "
            f"{manifest.layer_count} layers, {manifest.filament_mass_g} g {manifest.material}, "
            f"~{manifest.estimated_print_min} min on Bambu P2S."
        ),
        metrics={**manifest.to_dict(), "cloud_credits_used": 0},
    )


def dispatch_print(
    artifact_path: str | Path,
    mode: Mode = "sim",
    confirm: bool = False,
    out_dir: str | Path = "outputs",
) -> RunResult:
    """Dispatch a sliced ``.gcode.3mf`` to Bambu Lab P2S with mandatory hardware confirm gate."""
    if mode == "hardware" and not confirm:
        return RunResult(
            project="rapidprototyper",
            command="dispatch",
            mode=mode,
            status="blocked",
            summary="Hardware dispatch to Bambu Lab P2S requires explicit --confirm after reviewing the DFM and slice manifest.",
            metrics={"safety_gate": "active", "artifact": str(artifact_path), "cloud_credits_used": 0},
        )
    driver = sim if mode == "sim" else hardware
    outcome = driver.dispatch(artifact_path=artifact_path, confirm=confirm, out_dir=out_dir)
    return RunResult(
        project="rapidprototyper",
        command="dispatch",
        mode=mode,
        status=outcome["status"],
        summary=outcome["summary"],
        metrics=outcome["metrics"],
    )


def watch_print(
    mode: Mode = "sim",
    cycles: int = 5,
    inject_fault: str = "none",
    out_dir: str | Path = "outputs",
) -> RunResult:
    """Monitor Bambu Lab P2S thermal/layer telemetry with autonomous fault pause."""
    driver = sim if mode == "sim" else hardware
    outcome = driver.watch(cycles=cycles, inject_fault=inject_fault, out_dir=out_dir)
    return RunResult(
        project="rapidprototyper",
        command="watch",
        mode=mode,
        status=outcome["status"],
        summary=outcome["summary"],
        metrics=outcome["metrics"],
    )


def converse_and_build(
    utterance: str,
    current_part: str = "datacenter_taskboard",
    current_params: dict[str, Any] | None = None,
    out_dir: str | Path = "outputs",
    speak: bool = False,
) -> RunResult:
    """Parse a spoken/text engineering instruction and execute the resulting CAD/DFM step."""
    intent = parse_part_intent(utterance, current_part=current_part, current_params=current_params)
    tts_res = speak_local(intent.spoken_reply, execute=speak)

    if intent.action == "auto_repair":
        rep = run_auto_repair(part=intent.part, overrides=current_params, preset="defect", out_dir=out_dir)
        return RunResult(
            project="rapidprototyper",
            command="converse",
            mode="sim",
            status=rep.status,
            summary=rep.summary,
            metrics={
                "intent": intent.to_dict(),
                "tts": tts_res,
                "result": rep.metrics,
                "cloud_credits_used": 0,
            },
        )

    if intent.action == "inject_defect":
        gen = generate_part(part=intent.part, preset="defect", out_dir=out_dir)
        return RunResult(
            project="rapidprototyper",
            command="converse",
            mode="sim",
            status=gen.status,
            summary=gen.summary,
            metrics={
                "intent": intent.to_dict(),
                "tts": tts_res,
                "result": gen.metrics,
                "cloud_credits_used": 0,
            },
        )

    if intent.action == "dispatch_request":
        return RunResult(
            project="rapidprototyper",
            command="converse",
            mode="sim",
            status="confirmation_required",
            summary=intent.spoken_reply,
            metrics={
                "intent": intent.to_dict(),
                "tts": tts_res,
                "safety_gate": "active",
                "cloud_credits_used": 0,
            },
        )

    merged = dict(current_params or {})
    merged.update(intent.updates)
    gen = generate_part(part=intent.part, overrides=merged, preset="nominal", out_dir=out_dir)
    return RunResult(
        project="rapidprototyper",
        command="converse",
        mode="sim",
        status=gen.status,
        summary=gen.summary,
        metrics={
            "intent": intent.to_dict(),
            "tts": tts_res,
            "dfm_score": gen.metrics["dfm_score"],
            "params": gen.metrics["params"],
            "stl": gen.metrics["artifacts"]["stl"],
            "cloud_credits_used": 0,
        },
    )


def execute_workflow(
    mode: Mode = "sim",
    confirm: bool = False,
    out_dir: str | Path = "outputs",
) -> RunResult:
    """Run the flagship end-to-end RapidPrototyper pipeline (defect -> repair -> slice -> dispatch)."""
    if mode == "hardware" and not confirm:
        return RunResult(
            project="rapidprototyper",
            command="run",
            mode=mode,
            status="blocked",
            summary="Hardware execution requires --confirm after reviewing the DFM and slice plan.",
            metrics={"safety_gate": "active", "cloud_credits_used": 0},
        )

    t0 = time.perf_counter()
    rep = run_auto_repair(part="datacenter_taskboard", preset="defect", out_dir=out_dir)
    sl = run_slice(rep.metrics["v2_stl"], out_dir=out_dir)
    disp = dispatch_print(sl.metrics["gcode_3mf_path"], mode=mode, confirm=confirm, out_dir=out_dir)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    return RunResult(
        project="rapidprototyper",
        command="run",
        mode=mode,
        status="ok" if disp.status == "ok" else disp.status,
        summary=(
            f"End-to-end datacenter_taskboard: v1 ({rep.metrics['v1_score']}) -> "
            f"v2 ({rep.metrics['v2_score']}), sliced {sl.metrics['layer_count']} layers "
            f"({sl.metrics['filament_mass_g']} g), dispatched ({mode})."
        ),
        metrics={
            "part": "datacenter_taskboard",
            "v1_score": rep.metrics["v1_score"],
            "v2_score": rep.metrics["v2_score"],
            "v2_stl": rep.metrics["v2_stl"],
            "gcode_3mf": sl.metrics["gcode_3mf_path"],
            "layer_count": sl.metrics["layer_count"],
            "filament_mass_g": sl.metrics["filament_mass_g"],
            "estimated_print_min": sl.metrics["estimated_print_min"],
            "dispatch_status": disp.status,
            "elapsed_ms": elapsed_ms,
            "cloud_credits_used": 0,
        },
    )
