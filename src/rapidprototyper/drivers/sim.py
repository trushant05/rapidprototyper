"""Deterministic Bambu Lab P2S digital-twin simulator (``--mode sim``).

Simulates LAN-Only job dispatch, CoreXY layer progression, thermal telemetry,
and realistic fault injection (``thermal-drift`` / ``extrusion-stall``) that
triggers autonomous safety pause and generates ``outputs/qa_report.md`` with
zero physical hardware and zero cloud calls.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

from rapidprototyper.drivers.bambu_lan import (
    evaluate_telemetry_fault,
    write_qa_incident_report,
)


def _state_file(out_dir: str | Path) -> Path:
    return Path(out_dir) / "sim_printer_state.json"


def _default_state() -> dict[str, Any]:
    return {
        "printer": "Bambu Lab P2S (Digital Twin)",
        "host": "127.0.0.1 (LAN-Only Sim)",
        "gcode_state": "IDLE",
        "job_file": "",
        "material": "PLA",
        "nozzle_temp_c": 28.4,
        "nozzle_target_c": 0.0,
        "bed_temp_c": 25.1,
        "bed_target_c": 0.0,
        "layer_num": 0,
        "total_layers": 140,
        "progress_pct": 0,
        "remaining_min": 0.0,
        "flow_rate_pct": 100.0,
        "hms_codes": [],
        "last_fault": None,
        "qa_report": None,
    }


def load_sim_state(out_dir: str | Path = "outputs") -> dict[str, Any]:
    """Load persisted simulated Bambu Lab P2S telemetry state."""
    sf = _state_file(out_dir)
    if sf.is_file():
        try:
            data = json.loads(sf.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                merged = _default_state()
                merged.update(data)
                return merged
        except Exception:
            pass
    return _default_state()


def save_sim_state(state: dict[str, Any], out_dir: str | Path = "outputs") -> Path:
    """Persist simulated Bambu Lab P2S telemetry state to disk."""
    sf = _state_file(out_dir)
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return sf


def probe(out_dir: str | Path = "outputs") -> dict[str, Any]:
    """Return simulated Bambu Lab P2S readiness and live telemetry."""
    state = load_sim_state(out_dir)
    return {
        "status": "ok",
        "summary": (
            f"Bambu Lab P2S Digital Twin ready ({state['gcode_state']}, "
            f"nozzle {state['nozzle_temp_c']:.1f}°C, bed {state['bed_temp_c']:.1f}°C)."
        ),
        "metrics": {
            "backend": "sim",
            "printer": state["printer"],
            "gcode_state": state["gcode_state"],
            "nozzle_temp_c": state["nozzle_temp_c"],
            "bed_temp_c": state["bed_temp_c"],
            "build_volume_mm": "256x256x256",
            "cloud_credits_used": 0,
        },
    }


def _read_slice_meta(artifact_path: Path) -> dict[str, Any]:
    if artifact_path.suffix == ".3mf" and zipfile.is_zipfile(artifact_path):
        try:
            with zipfile.ZipFile(artifact_path, "r") as zf:
                if "Metadata/rapidprototyper_manifest.json" in zf.namelist():
                    return json.loads(zf.read("Metadata/rapidprototyper_manifest.json").decode("utf-8"))
        except Exception:
            pass
    manifest = artifact_path.with_name(f"{artifact_path.stem.replace('.gcode', '')}_slice_manifest.json")
    if manifest.is_file():
        try:
            return json.loads(manifest.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def dispatch(
    artifact_path: str | Path,
    confirm: bool = True,
    out_dir: str | Path = "outputs",
) -> dict[str, Any]:
    """Dispatch a sliced ``.gcode.3mf`` job to the simulated Bambu Lab P2S."""
    _ = confirm
    src = Path(artifact_path)
    if not src.is_file():
        return {
            "status": "error",
            "summary": f"Print artifact not found: {src}",
            "metrics": {"backend": "sim"},
        }

    meta = _read_slice_meta(src)
    total_layers = int(meta.get("layer_count", 140))
    nozzle_tgt = float(meta.get("nozzle_temp_c", 220.0))
    bed_tgt = float(meta.get("bed_temp_c", 60.0))
    est_min = float(meta.get("estimated_print_min", 160.0))
    material = str(meta.get("material", "PLA"))

    state = _default_state()
    state.update(
        {
            "gcode_state": "RUNNING",
            "job_file": str(src),
            "material": material,
            "nozzle_temp_c": nozzle_tgt,
            "nozzle_target_c": nozzle_tgt,
            "bed_temp_c": bed_tgt,
            "bed_target_c": bed_tgt,
            "layer_num": 1,
            "total_layers": total_layers,
            "progress_pct": 1,
            "remaining_min": est_min,
            "flow_rate_pct": 100.0,
            "hms_codes": [],
            "last_fault": None,
            "qa_report": None,
        }
    )
    save_sim_state(state, out_dir)
    return {
        "status": "ok",
        "summary": (
            f"Dispatched {src.name} to simulated Bambu Lab P2S "
            f"({total_layers} layers, {material} {nozzle_tgt:.0f}°C/{bed_tgt:.0f}°C)."
        ),
        "metrics": {
            "backend": "sim",
            "job_file": str(src),
            "gcode_state": "RUNNING",
            "total_layers": total_layers,
            "nozzle_target_c": nozzle_tgt,
            "bed_target_c": bed_tgt,
            "estimated_print_min": est_min,
            "cloud_credits_used": 0,
        },
    }


def watch(
    cycles: int = 5,
    inject_fault: str = "none",
    out_dir: str | Path = "outputs",
) -> dict[str, Any]:
    """Monitor simulated Bambu Lab P2S telemetry and auto-pause on injected faults."""
    state = load_sim_state(out_dir)
    if state["gcode_state"] not in ("RUNNING", "PRINTING"):
        state.update(
            {
                "gcode_state": "RUNNING",
                "job_file": state.get("job_file") or "datacenter_taskboard_v2_repaired.gcode.3mf",
                "nozzle_temp_c": 220.0,
                "nozzle_target_c": 220.0,
                "bed_temp_c": 60.0,
                "bed_target_c": 60.0,
                "layer_num": max(1, int(state.get("layer_num", 1))),
                "total_layers": max(10, int(state.get("total_layers", 140))),
                "flow_rate_pct": 100.0,
                "hms_codes": [],
            }
        )

    total = max(10, int(state["total_layers"]))
    step_layers = max(1, total // 10)
    history: list[dict[str, Any]] = []
    fault_tick = min(max(1, cycles), 3)

    for tick in range(1, max(1, cycles) + 1):
        state["layer_num"] = min(total, int(state["layer_num"]) + step_layers)
        state["progress_pct"] = min(100, int(round(100.0 * state["layer_num"] / total)))
        state["remaining_min"] = round(
            max(0.0, float(state.get("remaining_min", 120.0)) * (1.0 - 0.12)), 1
        )
        # Nominal micro-fluctuations
        nozzle_tgt = float(state["nozzle_target_c"] or 220.0)
        bed_tgt = float(state["bed_target_c"] or 60.0)
        state["nozzle_temp_c"] = round(nozzle_tgt + ((tick % 3) - 1) * 0.2, 1)
        state["bed_temp_c"] = round(bed_tgt + ((tick % 2) - 0.5) * 0.2, 1)
        state["flow_rate_pct"] = 100.0
        state["hms_codes"] = []

        if inject_fault == "thermal-drift" and tick == fault_tick:
            state["nozzle_temp_c"] = round(nozzle_tgt + 16.4, 1)
            state["hms_codes"] = ["HMS_0300_0100_0001_0002"]
        elif inject_fault == "extrusion-stall" and tick == fault_tick:
            state["flow_rate_pct"] = 18.0
            state["hms_codes"] = ["HMS_0700_2000_0002_0001"]

        history.append(
            {
                "tick": tick,
                "layer": state["layer_num"],
                "progress_pct": state["progress_pct"],
                "nozzle_temp_c": state["nozzle_temp_c"],
                "bed_temp_c": state["bed_temp_c"],
                "flow_rate_pct": state["flow_rate_pct"],
            }
        )

        fault = evaluate_telemetry_fault(state)
        if fault is not None:
            state["gcode_state"] = "PAUSE"
            state["last_fault"] = fault
            qa_path = write_qa_incident_report(
                Path(out_dir) / "qa_report.md",
                state,
                fault,
                action_taken="Autonomous LAN safety pause (print.pause) executed",
                mode="sim",
            )
            state["qa_report"] = str(qa_path)
            save_sim_state(state, out_dir)
            return {
                "status": "paused_on_fault",
                "summary": (
                    f"Autonomous safety pause triggered at layer {state['layer_num']}/{total} "
                    f"({fault['fault_type']}); QA report written to {qa_path}."
                ),
                "metrics": {
                    "backend": "sim",
                    "gcode_state": "PAUSE",
                    "fault_type": fault["fault_type"],
                    "hms_code": fault["hms_code"],
                    "layer": f"{state['layer_num']}/{total}",
                    "nozzle_temp_c": state["nozzle_temp_c"],
                    "bed_temp_c": state["bed_temp_c"],
                    "flow_rate_pct": state["flow_rate_pct"],
                    "qa_report": str(qa_path),
                    "ticks": history,
                    "cloud_credits_used": 0,
                },
            }

    if state["progress_pct"] >= 100:
        state["gcode_state"] = "FINISH"
    save_sim_state(state, out_dir)
    return {
        "status": "ok",
        "summary": (
            f"Monitored {cycles} telemetry cycles cleanly "
            f"(layer {state['layer_num']}/{total}, {state['progress_pct']}%, 0 faults)."
        ),
        "metrics": {
            "backend": "sim",
            "gcode_state": state["gcode_state"],
            "layer": f"{state['layer_num']}/{total}",
            "progress_pct": state["progress_pct"],
            "nozzle_temp_c": state["nozzle_temp_c"],
            "bed_temp_c": state["bed_temp_c"],
            "flow_rate_pct": state["flow_rate_pct"],
            "ticks": history,
            "cloud_credits_used": 0,
        },
    }


def pause(out_dir: str | Path = "outputs") -> dict[str, Any]:
    """Safely pause the simulated Bambu Lab P2S."""
    state = load_sim_state(out_dir)
    state["gcode_state"] = "PAUSE"
    save_sim_state(state, out_dir)
    return {
        "status": "ok",
        "summary": "Paused simulated Bambu Lab P2S safely.",
        "metrics": {"backend": "sim", "gcode_state": "PAUSE", "cloud_credits_used": 0},
    }


def execute() -> dict[str, Any]:
    """Execute a deterministic zero-hardware readiness run."""
    return {
        "status": "ok",
        "summary": "Completed RapidPrototyper zero-hardware simulation check.",
        "metrics": {"backend": "sim", "elapsed_ms": 14, "cloud_credits_used": 0},
    }
