"""Physical Bambu Lab P2S hardware driver (LAN-Only Mode + Developer Mode).

Wraps :mod:`rapidprototyper.drivers.bambu_lan` with strict ``--confirm`` safety
gating, implicit FTPS ``:990`` job upload, MQTTS ``:8883`` telemetry watch, and
autonomous pause on thermal drift or HMS faults. Zero Bambu Cloud calls.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from rapidprototyper.drivers.bambu_lan import (
    BambuLanClient,
    BambuLanConfig,
    evaluate_telemetry_fault,
    has_paho_mqtt,
    write_qa_incident_report,
)


def probe() -> dict[str, Any]:
    """Check whether Bambu Lab P2S LAN credentials and transport deps are ready."""
    cfg = BambuLanConfig.from_env()
    if not cfg.is_configured:
        return {
            "status": "not_configured",
            "summary": (
                "Set BAMBU_HOST, BAMBU_SERIAL, and BAMBU_ACCESS_CODE in .env "
                "(enable LAN-Only Mode + Developer Mode on the Bambu Lab P2S LCD)."
            ),
            "metrics": {
                "backend": "hardware",
                "protocol": "MQTTS :8883 + FTPS :990 (LAN-Only)",
                "paho_mqtt_installed": has_paho_mqtt(),
                "cloud_credits_used": 0,
            },
        }
    return {
        "status": "ok",
        "summary": f"Bambu Lab P2S LAN target configured at {cfg.host}:{cfg.mqtt_port} (serial {cfg.serial}).",
        "metrics": {
            "backend": "hardware",
            "host": cfg.host,
            "serial": cfg.serial,
            "mqtt_port": cfg.mqtt_port,
            "ftps_port": cfg.ftps_port,
            "paho_mqtt_installed": has_paho_mqtt(),
            "cloud_credits_used": 0,
        },
    }


def dispatch(
    artifact_path: str | Path,
    confirm: bool = False,
    out_dir: str | Path = "outputs",
) -> dict[str, Any]:
    """Upload a sliced ``.gcode.3mf`` over FTPS :990 and start print over MQTTS :8883."""
    _ = out_dir
    if not confirm:
        return {
            "status": "blocked",
            "summary": "Hardware dispatch to Bambu Lab P2S requires explicit --confirm.",
            "metrics": {"backend": "hardware", "safety_gate": "active"},
        }
    cfg = BambuLanConfig.from_env()
    if not cfg.is_configured:
        return {
            "status": "not_configured",
            "summary": "Missing BAMBU_HOST, BAMBU_SERIAL, or BAMBU_ACCESS_CODE in .env.",
            "metrics": {"backend": "hardware", "safety_gate": "confirmed"},
        }
    src = Path(artifact_path)
    if not src.is_file():
        return {
            "status": "error",
            "summary": f"Sliced artifact not found: {src}",
            "metrics": {"backend": "hardware"},
        }

    client = BambuLanClient(cfg)
    try:
        remote_name = client.upload_ftps(src)
        client.start_print(remote_name, subtask_name=src.stem)
        return {
            "status": "ok",
            "summary": f"Uploaded {remote_name} via FTPS :990 and started print on Bambu P2S ({cfg.host}).",
            "metrics": {
                "backend": "hardware",
                "host": cfg.host,
                "remote_file": remote_name,
                "protocol": "FTPS :990 + MQTTS :8883",
                "cloud_credits_used": 0,
            },
        }
    except Exception as exc:
        return {
            "status": "error",
            "summary": f"Bambu P2S LAN dispatch failed: {exc}",
            "metrics": {"backend": "hardware", "host": cfg.host, "cloud_credits_used": 0},
        }


def watch(
    cycles: int = 3,
    inject_fault: str = "none",
    out_dir: str | Path = "outputs",
) -> dict[str, Any]:
    """Poll live Bambu Lab P2S MQTTS :8883 telemetry and auto-pause on critical faults."""
    _ = inject_fault
    cfg = BambuLanConfig.from_env()
    if not cfg.is_configured:
        return {
            "status": "not_configured",
            "summary": "Missing BAMBU_HOST, BAMBU_SERIAL, or BAMBU_ACCESS_CODE in .env.",
            "metrics": {"backend": "hardware"},
        }

    client = BambuLanClient(cfg)
    latest: dict[str, Any] = {}
    try:
        for _ in range(max(1, cycles)):
            latest = client.poll_telemetry(timeout_s=4.0)
            fault = evaluate_telemetry_fault(latest)
            if fault is not None:
                client.pause_print()
                latest["gcode_state"] = "PAUSE"
                qa_path = write_qa_incident_report(
                    Path(out_dir) / "qa_report.md",
                    latest,
                    fault,
                    action_taken="Autonomous MQTTS :8883 print.pause executed",
                    mode="hardware",
                )
                return {
                    "status": "paused_on_fault",
                    "summary": f"Fault detected ({fault['fault_type']}); paused Bambu P2S and wrote {qa_path}.",
                    "metrics": {
                        "backend": "hardware",
                        "fault": fault,
                        "telemetry": latest,
                        "qa_report": str(qa_path),
                        "cloud_credits_used": 0,
                    },
                }
        return {
            "status": "ok",
            "summary": f"Bambu P2S nominal ({latest.get('gcode_state', 'IDLE')}, nozzle {latest.get('nozzle_temp_c', 0.0):.1f}°C).",
            "metrics": {
                "backend": "hardware",
                "telemetry": latest,
                "cloud_credits_used": 0,
            },
        }
    except Exception as exc:
        return {
            "status": "error",
            "summary": f"Bambu P2S LAN telemetry poll failed: {exc}",
            "metrics": {"backend": "hardware", "host": cfg.host},
        }


def pause() -> dict[str, Any]:
    """Send an immediate LAN Developer Mode pause command to the Bambu Lab P2S."""
    cfg = BambuLanConfig.from_env()
    if not cfg.is_configured:
        return {
            "status": "not_configured",
            "summary": "Missing Bambu LAN credentials in .env.",
            "metrics": {"backend": "hardware"},
        }
    try:
        BambuLanClient(cfg).pause_print()
        return {
            "status": "ok",
            "summary": f"Sent safe MQTTS pause command to Bambu Lab P2S ({cfg.host}).",
            "metrics": {"backend": "hardware", "gcode_state": "PAUSE"},
        }
    except Exception as exc:
        return {
            "status": "error",
            "summary": f"Failed to pause Bambu P2S: {exc}",
            "metrics": {"backend": "hardware"},
        }


def execute() -> dict[str, Any]:
    """Run a safe read-only LAN hardware status check for generic workflow execution."""
    return probe()
