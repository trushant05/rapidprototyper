"""Bambu Lab P2S LAN-Only + Developer Mode client (MQTTS :8883 + FTPS :990).

Connects strictly over the local area network with zero Bambu Cloud traffic.
Loads ``BAMBU_HOST``, ``BAMBU_SERIAL``, and ``BAMBU_ACCESS_CODE`` from process
environment variables or an ignored local ``.env`` file.
"""

from __future__ import annotations

import ftplib
import importlib.util
import json
import os
import ssl
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def load_dotenv(env_path: str | Path = ".env") -> dict[str, str]:
    """Read key=value pairs from a local ``.env`` file without external packages."""
    loaded: dict[str, str] = {}
    path = Path(env_path)
    if not path.is_file():
        return loaded
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val
            loaded[key] = val
    return loaded


def has_paho_mqtt() -> bool:
    """Return True if ``paho-mqtt`` is available for live MQTTS telemetry."""
    return importlib.util.find_spec("paho.mqtt.client") is not None


@dataclass(frozen=True)
class BambuLanConfig:
    """LAN-Only connection settings for a Bambu Lab P2S printer."""

    host: str
    serial: str
    access_code: str
    mqtt_port: int = 8883
    ftps_port: int = 990
    username: str = "bblp"

    @classmethod
    def from_env(cls, env_path: str | Path = ".env") -> "BambuLanConfig":
        """Build LAN config from environment variables / local ``.env``."""
        load_dotenv(env_path)
        host = os.environ.get("BAMBU_HOST") or os.environ.get("DEVICE_HOST") or ""
        serial = os.environ.get("BAMBU_SERIAL") or ""
        access_code = (
            os.environ.get("BAMBU_ACCESS_CODE")
            or os.environ.get("DEVICE_ACCESS_CODE")
            or ""
        )
        mqtt_port = int(os.environ.get("BAMBU_MQTT_PORT", "8883"))
        ftps_port = int(os.environ.get("BAMBU_FTPS_PORT", "990"))
        return cls(
            host=host.strip(),
            serial=serial.strip(),
            access_code=access_code.strip(),
            mqtt_port=mqtt_port,
            ftps_port=ftps_port,
        )

    @property
    def is_configured(self) -> bool:
        """Return True when host, serial, and access code are all provided."""
        return bool(self.host and self.serial and self.access_code)

    @property
    def report_topic(self) -> str:
        """MQTT topic where Bambu P2S publishes printer telemetry reports."""
        return f"device/{self.serial}/report"

    @property
    def request_topic(self) -> str:
        """MQTT topic where Bambu P2S receives LAN Developer Mode commands."""
        return f"device/{self.serial}/request"


class ImplicitFTP_TLS(ftplib.FTP_TLS):
    """Implicit FTPS client (port 990) with TLS session reuse for Bambu P2S."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._sock: Any = None

    @property
    def sock(self) -> Any:
        return self._sock

    @sock.setter
    def sock(self, value: Any) -> None:
        if value is not None and not isinstance(value, ssl.SSLSocket):
            value = self.context.wrap_socket(value, server_hostname=self.host)
        self._sock = value

    def ntransfercmd(self, cmd: str, rest: Any = None) -> tuple[Any, Any]:
        """Open a protected passive FTPS data socket reusing the control TLS session."""
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            session = getattr(self.sock, "session", None)
            conn = self.context.wrap_socket(
                conn, server_hostname=self.host, session=session
            )
        return conn, size


def evaluate_telemetry_fault(telemetry: dict[str, Any]) -> dict[str, Any] | None:
    """Detect thermal drift, extrusion stall, or critical HMS printer faults."""
    nozzle_cur = float(telemetry.get("nozzle_temp_c", 0.0))
    nozzle_tgt = float(telemetry.get("nozzle_target_c", 0.0))
    bed_cur = float(telemetry.get("bed_temp_c", 0.0))
    bed_tgt = float(telemetry.get("bed_target_c", 0.0))
    flow_pct = float(telemetry.get("flow_rate_pct", 100.0))
    hms_codes = list(telemetry.get("hms_codes", []))
    state = str(telemetry.get("gcode_state", "IDLE")).upper()

    if state in ("RUNNING", "PRINTING") and nozzle_tgt >= 150.0:
        drift = nozzle_cur - nozzle_tgt
        if abs(drift) >= 12.0:
            return {
                "fault_type": "thermal-drift",
                "severity": "critical",
                "reason": (
                    f"Nozzle thermal drift {drift:+.1f}°C ({nozzle_cur:.1f}°C vs "
                    f"{nozzle_tgt:.1f}°C target) exceeded ±12°C safety limit."
                ),
                "hms_code": hms_codes[0] if hms_codes else "HMS_0300_0100_0001_0002",
            }
    if state in ("RUNNING", "PRINTING") and bed_tgt >= 45.0:
        bed_drift = bed_cur - bed_tgt
        if abs(bed_drift) >= 10.0:
            return {
                "fault_type": "thermal-drift",
                "severity": "critical",
                "reason": (
                    f"Bed thermal drift {bed_drift:+.1f}°C ({bed_cur:.1f}°C vs "
                    f"{bed_tgt:.1f}°C target) exceeded ±10°C safety limit."
                ),
                "hms_code": hms_codes[0] if hms_codes else "HMS_0300_0200_0001_0001",
            }
    if state in ("RUNNING", "PRINTING") and flow_pct < 35.0:
        return {
            "fault_type": "extrusion-stall",
            "severity": "critical",
            "reason": (
                f"Extruder flow collapsed to {flow_pct:.0f}% (filament jam / nozzle clog detected)."
            ),
            "hms_code": hms_codes[0] if hms_codes else "HMS_0700_2000_0002_0001",
        }
    for code in hms_codes:
        if str(code).startswith(("HMS_0300", "HMS_0700", "0300_", "0700_")):
            return {
                "fault_type": "hms-alert",
                "severity": "critical",
                "reason": f"Bambu HMS critical health alert raised: {code}.",
                "hms_code": str(code),
            }
    return None


def write_qa_incident_report(
    out_path: str | Path,
    telemetry: dict[str, Any],
    fault: dict[str, Any],
    action_taken: str,
    mode: str,
) -> Path:
    """Write a structured Markdown Print QA Incident Report upon autonomous pause."""
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report = f"""# RapidPrototyper — Print QA Incident Report

- **Timestamp:** {ts}
- **Printer:** Bambu Lab P2S (`--mode {mode}`)
- **Job Artifact:** `{telemetry.get('job_file', 'unknown')}`
- **Fault Classification:** `{fault['fault_type']}` ({fault['severity'].upper()})
- **HMS Code:** `{fault.get('hms_code', 'N/A')}`
- **Autonomous Action Taken:** **{action_taken}**

## Telemetry Snapshot at Fault Trigger

| Signal | Measured | Target / Nominal | Status |
| :--- | :--- | :--- | :--- |
| **G-Code State** | `{telemetry.get('gcode_state', 'PAUSE')}` | `RUNNING` | PAUSED |
| **Layer Progress** | `{telemetry.get('layer_num', 0)} / {telemetry.get('total_layers', 0)}` ({telemetry.get('progress_pct', 0)}%) | Continuous | Halted |
| **Nozzle Temperature** | `{telemetry.get('nozzle_temp_c', 0.0):.1f} °C` | `{telemetry.get('nozzle_target_c', 220.0):.1f} °C` | {"ALERT" if fault['fault_type'] == 'thermal-drift' else "OK"} |
| **Bed Temperature** | `{telemetry.get('bed_temp_c', 0.0):.1f} °C` | `{telemetry.get('bed_target_c', 60.0):.1f} °C` | OK |
| **Extruder Flow Rate** | `{telemetry.get('flow_rate_pct', 100.0):.0f}%` | `100%` | {"ALERT" if fault['fault_type'] == 'extrusion-stall' else "OK"} |

## Root-Cause Diagnosis

{fault['reason']}

## Operator Recovery Checklist

1. Inspect the Bambu Lab P2S chamber and hotend thermistor / PTFE feed path physically.
2. Verify SFP/SC part adhesion on the textured PEI build plate before deciding to resume or abort.
3. Clear the HMS warning on the P2S touchscreen (or via local LAN Developer Mode) before issuing a resume command.
4. Confirm zero cloud telemetry leaked — all MQTTS `:8883` and FTPS `:990` traffic remained strictly on local LAN.
"""
    target.write_text(report, encoding="utf-8")
    return target


class BambuLanClient:
    """Air-gapped LAN-Only + Developer Mode transport for Bambu Lab P2S."""

    def __init__(self, config: BambuLanConfig) -> None:
        self.config = config
        self._seq = 100

    def _next_seq(self) -> str:
        self._seq += 1
        return str(self._seq)

    def _tls_context(self) -> ssl.SSLContext:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    def upload_ftps(self, local_path: str | Path, remote_name: str | None = None) -> str:
        """Upload a sliced ``.gcode.3mf`` directly to the Bambu P2S via implicit FTPS :990."""
        src = Path(local_path)
        if not src.is_file():
            raise FileNotFoundError(f"Sliced print file not found: {src}")
        dest_name = remote_name or src.name
        ftp = ImplicitFTP_TLS(context=self._tls_context())
        ftp.connect(self.config.host, self.config.ftps_port, timeout=15)
        ftp.login(self.config.username, self.config.access_code)
        ftp.prot_p()
        try:
            with src.open("rb") as fh:
                ftp.storbinary(f"STOR /{dest_name}", fh)
        finally:
            try:
                ftp.quit()
            except Exception:
                ftp.close()
        return dest_name

    def _mqtt_exchange(
        self,
        publish_payload: dict[str, Any] | None = None,
        wait_for_report: bool = True,
        timeout_s: float = 5.0,
    ) -> dict[str, Any]:
        """Connect over MQTTS :8883, optionally publish a request, and read latest telemetry."""
        if not has_paho_mqtt():
            raise RuntimeError(
                "paho-mqtt is required for live Bambu P2S LAN MQTTS (:8883). "
                "Install with: pip install paho-mqtt (or pixi install -e hardware)"
            )
        import paho.mqtt.client as mqtt  # type: ignore[import-not-found]

        received: dict[str, Any] = {}
        connected = {"ok": False}

        def on_connect(client: Any, _userdata: Any, _flags: Any, rc: int, *_extra: Any) -> None:
            if rc == 0:
                connected["ok"] = True
                client.subscribe(self.config.report_topic)
                if publish_payload is not None:
                    client.publish(self.config.request_topic, json.dumps(publish_payload))

        def on_message(_client: Any, _userdata: Any, msg: Any) -> None:
            try:
                data = json.loads(msg.payload.decode("utf-8", errors="ignore"))
                if isinstance(data, dict) and "print" in data:
                    received.update(data["print"])
            except Exception:
                pass

        callback_api = getattr(mqtt, "CallbackAPIVersion", None)
        if callback_api is not None:
            client = mqtt.Client(callback_api.VERSION1)
        else:
            client = mqtt.Client()
        client.username_pw_set(self.config.username, self.config.access_code)
        client.tls_set(cert_reqs=ssl.CERT_NONE)
        client.tls_insecure_set(True)
        client.on_connect = on_connect
        client.on_message = on_message
        client.connect(self.config.host, self.config.mqtt_port, keepalive=30)
        client.loop_start()
        try:
            deadline = time.monotonic() + timeout_s
            while time.monotonic() < deadline:
                if connected["ok"] and (not wait_for_report or bool(received)):
                    break
                time.sleep(0.1)
        finally:
            client.loop_stop()
            client.disconnect()

        return received

    def poll_telemetry(self, timeout_s: float = 5.0) -> dict[str, Any]:
        """Request a full status push (``pushall``) and normalize Bambu P2S telemetry."""
        raw = self._mqtt_exchange(
            publish_payload={
                "pushing": {"sequence_id": self._next_seq(), "command": "pushall"}
            },
            wait_for_report=True,
            timeout_s=timeout_s,
        )
        hms_raw = raw.get("hms", []) or []
        hms_codes = [
            f"HMS_{int(item.get('attr', 0)):08X}_{int(item.get('code', 0)):08X}"
            for item in hms_raw
            if isinstance(item, dict)
        ]
        return {
            "host": self.config.host,
            "serial": self.config.serial,
            "gcode_state": str(raw.get("gcode_state", "IDLE")),
            "nozzle_temp_c": float(raw.get("nozzle_temper", 0.0)),
            "nozzle_target_c": float(raw.get("nozzle_target_temper", 0.0)),
            "bed_temp_c": float(raw.get("bed_temper", 0.0)),
            "bed_target_c": float(raw.get("bed_target_temper", 0.0)),
            "layer_num": int(raw.get("layer_num", 0)),
            "total_layers": int(raw.get("total_layer_num", 0)),
            "progress_pct": int(raw.get("mc_percent", 0)),
            "remaining_min": int(raw.get("mc_remaining_time", 0)),
            "flow_rate_pct": 100.0,
            "hms_codes": hms_codes,
            "job_file": str(raw.get("subtask_name", "")),
        }

    def start_print(self, remote_filename: str, subtask_name: str | None = None) -> dict[str, Any]:
        """Publish LAN Developer Mode ``project_file`` command to begin printing."""
        payload = {
            "print": {
                "sequence_id": self._next_seq(),
                "command": "project_file",
                "param": "Metadata/plate_1.gcode",
                "project_id": "0",
                "profile_id": "0",
                "task_id": "0",
                "subtask_id": "0",
                "subtask_name": subtask_name or Path(remote_filename).stem,
                "url": f"ftp:///{remote_filename}",
                "bed_leveling": True,
                "flow_cali": False,
                "vibration_cali": False,
                "layer_inspect": False,
                "use_ams": False,
                "timelapse": False,
            }
        }
        return self._mqtt_exchange(publish_payload=payload, wait_for_report=False, timeout_s=3.0)

    def pause_print(self) -> dict[str, Any]:
        """Publish an immediate safe ``pause`` command over MQTTS :8883."""
        payload = {
            "print": {
                "sequence_id": self._next_seq(),
                "command": "pause",
                "param": "",
            }
        }
        return self._mqtt_exchange(publish_payload=payload, wait_for_report=False, timeout_s=3.0)
