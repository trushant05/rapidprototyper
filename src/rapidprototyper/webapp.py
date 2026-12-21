"""Air-gapped mobile-first PWA & desktop 3D CAD/DFM/Bambu Studio web server.

Runs strictly on the Python standard library (``http.server.ThreadingHTTPServer``)
with **zero external CDNs, zero Google Fonts, and zero cloud calls**, serving:

- An installable mobile-responsive Obsidian PWA (``manifest.json``, ``sw.js``,
  ``icon.svg``) reachable from any phone, tablet, or laptop over local LAN.
- A pure-JS HTML5 Canvas 3D shaded + feature-wireframe STL viewer with orbit,
  pinch/wheel zoom, and live reload on parametric or voice updates.
- Push-to-talk microphone & text chat -> ``/api/voice`` + optional TTS reply.
- Live 5-point DFM scorecard, one-click ``v1 -> v2`` Auto-Repair, Bambu Lab P2S
  safety-gated Confirm Print dispatch, and thermal-drift/extrusion-stall watch.
"""

from __future__ import annotations

import json
import socket
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from rapidprototyper.cad_engine import Mesh, export_all_formats
from rapidprototyper.core import (
    dispatch_print,
    watch_print,
)
from rapidprototyper.dfm import auto_repair_part, check_dfm
from rapidprototyper.drivers import hardware, sim
from rapidprototyper.parts import PART_SPECS, build_part, resolve_params
from rapidprototyper.slicer import slice_stl
from rapidprototyper.voice import detect_voice_backends, parse_part_intent, speak_local

ICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64" fill="none">
  <rect x="2" y="2" width="60" height="60" rx="14" fill="#050505" stroke="#1E1E26" stroke-width="2"/>
  <polygon points="32,12 50,22 50,42 32,52 14,42 14,22" stroke="#38BDF8" stroke-width="2.6" fill="rgba(56,189,248,0.12)"/>
  <circle cx="32" cy="32" r="5.5" fill="#F8FAFC"/>
</svg>
"""

MANIFEST_JSON = {
    "name": "RapidPrototyper 3D Studio",
    "short_name": "RapidProto",
    "description": "Air-gapped voice-to-CAD, DFM auto-repair, and LAN Bambu Lab P2S controller.",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#050505",
    "theme_color": "#050505",
    "icons": [
        {
            "src": "/icon.svg",
            "sizes": "any",
            "type": "image/svg+xml",
            "purpose": "any maskable",
        }
    ],
}

SW_JS = """self.addEventListener('install', (e) => { self.skipWaiting(); });
self.addEventListener('activate', (e) => { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
});
"""


def _detect_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return str(s.getsockname()[0])
    except Exception:
        return "127.0.0.1"


class StudioState:
    """Thread-safe workspace state backing the RapidPrototyper Web Studio."""

    def __init__(self, out_dir: str | Path = "outputs", mode: str = "sim") -> None:
        self.lock = threading.RLock()
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.mode = mode if mode in ("sim", "hardware") else "sim"
        self.part = "datacenter_taskboard"
        self.params: dict[str, Any] = resolve_params(self.part)
        self.material = "PLA"
        self.layer_height_mm = 0.20
        self.infill_ratio = 0.20
        self.mesh: Mesh | None = None
        self.artifacts: dict[str, str] = {}
        self.dfm: dict[str, Any] = {}
        self.slice_manifest: dict[str, Any] = {}
        self.printer: dict[str, Any] = sim.load_sim_state(self.out_dir)
        self.qa_report_md: str = ""
        self.chat_log: list[dict[str, str]] = [
            {
                "role": "system",
                "text": "RapidPrototyper Studio ready (100% local · 0 cloud credits). Tap Mic or drag sliders.",
            }
        ]
        self.rebuild(self.part, self.params)

    def rebuild(
        self,
        part: str | None = None,
        overrides: dict[str, Any] | None = None,
        preset: str = "nominal",
    ) -> dict[str, Any]:
        """Rebuild parametric part, re-run 5-point DFM, and re-slice locally."""
        with self.lock:
            target_part = part or self.part
            base_overrides = dict(overrides) if overrides is not None else {}
            if part is not None and part != self.part and not base_overrides:
                params = resolve_params(target_part, preset=preset)
            else:
                merged = resolve_params(target_part, preset=preset)
                if target_part == self.part and preset == "nominal":
                    merged.update({k: v for k, v in self.params.items() if k in merged})
                merged.update(base_overrides)
                params = resolve_params(target_part, overrides=merged, preset="nominal")

            mesh, params = build_part(target_part, overrides=params, preset="nominal")
            arts = export_all_formats(mesh, out_dir=self.out_dir, stem=target_part, params=params)
            dfm_rep = check_dfm(arts["stl"], params=params)
            export_all_formats(
                mesh,
                out_dir=self.out_dir,
                stem=target_part,
                params=params,
                dfm_summary=f"DFM {dfm_rep.score} {'PASS' if dfm_rep.passed else 'FAIL'}",
            )
            sl = slice_stl(
                arts["stl"],
                out_dir=self.out_dir,
                layer_height_mm=self.layer_height_mm,
                infill_ratio=self.infill_ratio,
                material=self.material,
            )

            self.part = target_part
            self.params = params
            self.mesh = mesh
            self.artifacts = arts
            self.dfm = dfm_rep.to_dict()
            self.slice_manifest = sl.to_dict()
            return self.snapshot()

    def run_repair(self) -> dict[str, Any]:
        """Apply closed-loop DFM auto-repair to the active part and reload."""
        with self.lock:
            res = auto_repair_part(
                part=self.part,
                overrides=self.params,
                preset="nominal",
                out_dir=self.out_dir,
            )
            self.params = dict(res["v2_params"])
            snap = self.rebuild(self.part, self.params)
            snap["repair_summary"] = {
                "v1_score": res["v1_score"],
                "v2_score": res["v2_score"],
                "repairs_applied": res["repairs_applied"],
            }
            self.chat_log.append(
                {
                    "role": "assistant",
                    "text": f"Auto-Repair complete: {res['v1_score']} → {res['v2_score']} ({len(res['repairs_applied'])} fixes applied).",
                }
            )
            snap["chat_log"] = self.chat_log[-14:]
            return snap

    def handle_voice(self, text: str, local_tts: bool = False) -> dict[str, Any]:
        """Process a voice/text prompt, mutate CAD/DFM state, and return spoken reply."""
        with self.lock:
            self.chat_log.append({"role": "user", "text": text})
            intent = parse_part_intent(text, current_part=self.part, current_params=self.params)
            if intent.slice_options:
                if "material" in intent.slice_options:
                    self.material = str(intent.slice_options["material"])
                if "layer_height_mm" in intent.slice_options:
                    self.layer_height_mm = float(intent.slice_options["layer_height_mm"])
                if "infill_ratio" in intent.slice_options:
                    self.infill_ratio = float(intent.slice_options["infill_ratio"])

            if intent.action == "auto_repair":
                snap = self.run_repair()
                reply = f"Auto-repair complete. DFM is now {self.dfm.get('score', '5/5')}."
            elif intent.action == "inject_defect":
                snap = self.rebuild(part=intent.part, overrides={}, preset="defect")
                reply = f"Injected v1 defect preset on {intent.part.replace('_', ' ')}. DFM score is {self.dfm.get('score')}."
            elif intent.action == "dispatch_request":
                snap = self.snapshot()
                reply = intent.spoken_reply
            else:
                overrides = dict(self.params) if intent.part == self.part else {}
                overrides.update(intent.updates)
                snap = self.rebuild(part=intent.part, overrides=overrides, preset="nominal")
                reply = f"{intent.spoken_reply} DFM score: {self.dfm.get('score')}."

            self.chat_log.append({"role": "assistant", "text": reply})
            speak_local(reply, execute=local_tts)
            snap["spoken_reply"] = reply
            snap["intent"] = intent.to_dict()
            snap["chat_log"] = self.chat_log[-14:]
            return snap

    def handle_dispatch(self, confirm: bool, mode: str | None = None) -> dict[str, Any]:
        """Dispatch the active sliced ``.gcode.3mf`` with mandatory confirmation gate."""
        with self.lock:
            target_mode = mode if mode in ("sim", "hardware") else self.mode
            if not confirm:
                return {
                    "status": "blocked",
                    "summary": "Confirmation gate active: tick Confirm Print before sending to Bambu Lab P2S.",
                    "state": self.snapshot(),
                }
            artifact = self.slice_manifest.get("gcode_3mf_path", "")
            res = dispatch_print(artifact, mode=target_mode, confirm=True, out_dir=self.out_dir)  # type: ignore[arg-type]
            if target_mode == "sim":
                self.printer = sim.load_sim_state(self.out_dir)
            self.chat_log.append({"role": "assistant", "text": res.summary})
            return {"status": res.status, "summary": res.summary, "metrics": res.metrics, "state": self.snapshot()}

    def handle_watch(self, inject_fault: str = "none", mode: str | None = None) -> dict[str, Any]:
        """Poll Bambu Lab P2S telemetry or simulate fault-triggered autonomous pause."""
        with self.lock:
            target_mode = mode if mode in ("sim", "hardware") else self.mode
            res = watch_print(mode=target_mode, cycles=4, inject_fault=inject_fault, out_dir=self.out_dir)  # type: ignore[arg-type]
            if target_mode == "sim":
                self.printer = sim.load_sim_state(self.out_dir)
            elif "telemetry" in res.metrics:
                self.printer.update(res.metrics["telemetry"])
            qa_file = Path(self.out_dir) / "qa_report.md"
            if qa_file.is_file():
                self.qa_report_md = qa_file.read_text(encoding="utf-8")
            self.chat_log.append({"role": "assistant", "text": res.summary})
            return {"status": res.status, "summary": res.summary, "metrics": res.metrics, "state": self.snapshot()}

    def handle_pause(self, mode: str | None = None) -> dict[str, Any]:
        """Pause active print safely."""
        with self.lock:
            target_mode = mode if mode in ("sim", "hardware") else self.mode
            res = sim.pause(self.out_dir) if target_mode == "sim" else hardware.pause()
            if target_mode == "sim":
                self.printer = sim.load_sim_state(self.out_dir)
            self.chat_log.append({"role": "assistant", "text": res["summary"]})
            return {"status": res["status"], "summary": res["summary"], "state": self.snapshot()}

    def snapshot(self) -> dict[str, Any]:
        """Return full JSON studio state for frontend synchronization."""
        with self.lock:
            return {
                "mode": self.mode,
                "part": self.part,
                "parts_catalog": {
                    k: {"title": v["title"], "description": v["description"]}
                    for k, v in PART_SPECS.items()
                },
                "params": self.params,
                "material": self.material,
                "layer_height_mm": self.layer_height_mm,
                "infill_ratio": self.infill_ratio,
                "mesh_stats": self.mesh.stats() if self.mesh else {},
                "dfm": self.dfm,
                "slice": self.slice_manifest,
                "printer": self.printer,
                "qa_report_md": self.qa_report_md,
                "voice_backends": detect_voice_backends(),
                "chat_log": self.chat_log[-14:],
                "cloud_credits_used": 0,
            }


INDEX_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<meta name="theme-color" content="#050505" />
<meta name="apple-mobile-web-app-capable" content="yes" />
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
<link rel="manifest" href="/manifest.json" />
<link rel="icon" href="/icon.svg" type="image/svg+xml" />
<title>RapidPrototyper — Air-Gapped 3D Studio</title>
<style>
  :root {
    --bg: #050505;
    --surface: #0b0b0e;
    --surface-2: #121218;
    --border: #1e1e26;
    --text: #f4f4f6;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-dim: rgba(56, 189, 248, 0.14);
    --green: #22c55e;
    --green-dim: rgba(34, 197, 94, 0.15);
    --red: #f43f5e;
    --red-dim: rgba(244, 63, 94, 0.16);
    --amber: #f59e0b;
    --amber-dim: rgba(245, 158, 11, 0.16);
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; background: var(--bg); color: var(--text);
    font-family: var(--sans); -webkit-font-smoothing: antialiased;
    min-height: 100vh; overflow-x: hidden;
  }
  header {
    position: sticky; top: 0; z-index: 30;
    background: rgba(5, 5, 5, 0.92); backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
    padding: 10px 16px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  }
  .brand { display: flex; align-items: center; gap: 10px; }
  .brand img { width: 28px; height: 28px; }
  .brand h1 { margin: 0; font-size: 16px; letter-spacing: -0.02em; }
  .brand small { color: var(--muted); font-family: var(--mono); font-size: 11px; display: block; }
  .pills { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  .pill {
    font-family: var(--mono); font-size: 11px; padding: 4px 8px; border-radius: 999px;
    border: 1px solid var(--border); background: var(--surface); color: var(--muted);
  }
  .pill.cyan { border-color: rgba(56,189,248,0.45); background: var(--accent-dim); color: var(--accent); }
  .pill.green { border-color: rgba(34,197,94,0.45); background: var(--green-dim); color: var(--green); }
  .pill.red { border-color: rgba(244,63,94,0.5); background: var(--red-dim); color: var(--red); }
  .pill.amber { border-color: rgba(245,158,11,0.5); background: var(--amber-dim); color: var(--amber); }

  main {
    display: grid; gap: 14px; padding: 14px; max-width: 1520px; margin: 0 auto;
    grid-template-columns: 1fr;
  }
  @media (min-width: 980px) {
    main { grid-template-columns: minmax(0, 1.35fr) minmax(330px, 0.9fr) minmax(330px, 0.9fr); align-items: start; }
  }
  .card {
    background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px; display: flex; flex-direction: column; gap: 12px;
  }
  .card-title {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    font-size: 13px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted);
  }
  .part-tabs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
  .part-tab {
    background: var(--surface-2); border: 1px solid var(--border); color: var(--muted);
    padding: 8px 6px; border-radius: 8px; font-size: 12px; font-weight: 600; cursor: pointer;
    text-align: center; transition: all 0.15s ease;
  }
  .part-tab.active {
    border-color: var(--accent); background: var(--accent-dim); color: var(--text);
  }
  .viewport-wrap {
    position: relative; width: 100%; aspect-ratio: 4 / 3; min-height: 290px;
    background: radial-gradient(circle at 50% 35%, #0d1620 0%, #050505 72%);
    border: 1px solid var(--border); border-radius: 10px; overflow: hidden; touch-action: none;
  }
  canvas#viewer { width: 100%; height: 100%; display: block; cursor: grab; }
  canvas#viewer:active { cursor: grabbing; }
  #blueprintBox {
    position: absolute; inset: 0; background: #050505; display: none; overflow: auto; padding: 6px;
  }
  #blueprintBox img { width: 100%; height: 100%; object-fit: contain; }
  .view-toolbar {
    position: absolute; top: 8px; left: 8px; right: 8px; display: flex; justify-content: space-between;
    pointer-events: none; gap: 6px; flex-wrap: wrap;
  }
  .view-toolbar .group { display: flex; gap: 5px; pointer-events: auto; }
  .mini-btn {
    background: rgba(11, 11, 14, 0.85); color: var(--text); border: 1px solid var(--border);
    border-radius: 7px; padding: 5px 9px; font-size: 11px; font-family: var(--mono); cursor: pointer;
  }
  .mini-btn.active, .mini-btn:hover { border-color: var(--accent); color: var(--accent); }
  .viewport-hud {
    position: absolute; bottom: 8px; left: 10px; right: 10px; display: flex;
    justify-content: space-between; pointer-events: none;
    font-family: var(--mono); font-size: 11px; color: var(--muted);
  }
  .download-row { display: flex; gap: 8px; flex-wrap: wrap; }
  .download-row a {
    flex: 1; text-align: center; text-decoration: none; font-family: var(--mono); font-size: 11px;
    padding: 7px 10px; border-radius: 8px; background: var(--surface-2);
    border: 1px solid var(--border); color: var(--text);
  }
  .download-row a:hover { border-color: var(--accent); color: var(--accent); }

  .slider-group { display: flex; flex-direction: column; gap: 9px; }
  .slider-row { display: flex; flex-direction: column; gap: 4px; }
  .slider-head {
    display: flex; justify-content: space-between; font-size: 12px; font-family: var(--mono);
  }
  .slider-head span:last-child { color: var(--accent); font-weight: 600; }
  input[type="range"] { width: 100%; accent-color: var(--accent); cursor: pointer; }

  .btn {
    border: 1px solid var(--border); background: var(--surface-2); color: var(--text);
    padding: 10px 12px; border-radius: 9px; font-size: 13px; font-weight: 600;
    cursor: pointer; transition: all 0.15s ease; display: inline-flex; align-items: center;
    justify-content: center; gap: 6px;
  }
  .btn:hover { border-color: var(--accent); }
  .btn.primary { background: var(--accent); color: #041019; border-color: var(--accent); }
  .btn.primary:hover { filter: brightness(1.08); }
  .btn.danger { background: var(--red-dim); border-color: rgba(244,63,94,0.5); color: #fda4af; }
  .btn.warn { background: var(--amber-dim); border-color: rgba(245,158,11,0.5); color: #fcd34d; }
  .btn.ok { background: var(--green-dim); border-color: rgba(34,197,94,0.5); color: #86efac; }
  .btn:disabled { opacity: 0.45; cursor: not-allowed; }
  .btn-row { display: flex; gap: 8px; flex-wrap: wrap; }
  .btn-row > * { flex: 1; min-width: 110px; }

  .voice-box { display: flex; gap: 6px; }
  .voice-box input {
    flex: 1; background: var(--surface-2); border: 1px solid var(--border); border-radius: 9px;
    padding: 10px 11px; color: var(--text); font-size: 13px; outline: none;
  }
  .voice-box input:focus { border-color: var(--accent); }
  .mic-btn { min-width: 48px; }
  .mic-btn.listening { background: var(--red); border-color: var(--red); color: #fff; animation: pulse 1.1s infinite; }
  @keyframes pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(244,63,94,0.5);} 50% { box-shadow: 0 0 0 8px rgba(244,63,94,0);} }
  .chips { display: flex; flex-wrap: wrap; gap: 5px; }
  .chip {
    background: var(--surface-2); border: 1px solid var(--border); color: var(--muted);
    font-size: 11px; padding: 5px 8px; border-radius: 999px; cursor: pointer;
  }
  .chip:hover { border-color: var(--accent); color: var(--text); }
  .chat-log {
    max-height: 145px; overflow-y: auto; display: flex; flex-direction: column; gap: 6px;
    padding: 8px; background: #070709; border: 1px solid var(--border); border-radius: 8px;
    font-size: 12px;
  }
  .msg { line-height: 1.38; }
  .msg.user { color: var(--accent); }
  .msg.assistant { color: #e2e8f0; }
  .msg.system { color: var(--muted); font-family: var(--mono); font-size: 11px; }

  .dfm-list { display: flex; flex-direction: column; gap: 6px; }
  .dfm-item {
    display: flex; justify-content: space-between; align-items: flex-start; gap: 8px;
    padding: 8px 10px; border-radius: 8px; background: var(--surface-2); border: 1px solid var(--border);
    font-size: 12px;
  }
  .dfm-item.pass { border-left: 3px solid var(--green); }
  .dfm-item.fail { border-left: 3px solid var(--red); background: rgba(244,63,94,0.06); }
  .dfm-name { font-family: var(--mono); font-weight: 600; font-size: 11px; color: var(--text); }
  .dfm-meta { color: var(--muted); font-size: 11px; margin-top: 2px; }
  .hint-box {
    background: rgba(245,158,11,0.08); border: 1px solid rgba(245,158,11,0.35);
    border-radius: 8px; padding: 8px 10px; font-size: 11px; font-family: var(--mono); color: #fde68a;
  }

  .stat-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }
  .stat {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 8px; padding: 8px 10px;
  }
  .stat label { font-size: 10px; text-transform: uppercase; color: var(--muted); font-family: var(--mono); display: block; }
  .stat strong { font-size: 15px; font-family: var(--mono); color: var(--text); }
  .progress-bar { width: 100%; height: 8px; border-radius: 999px; background: var(--surface-2); overflow: hidden; border: 1px solid var(--border); }
  .progress-fill { height: 100%; background: linear-gradient(90deg, #0284c7, #38bdf8); width: 0%; transition: width 0.25s ease; }
  .confirm-row {
    display: flex; align-items: center; gap: 8px; font-size: 12px;
    background: rgba(56,189,248,0.06); border: 1px solid rgba(56,189,248,0.28);
    padding: 8px 10px; border-radius: 8px;
  }
  .confirm-row input { width: 16px; height: 16px; accent-color: var(--accent); }
  pre.qa-box {
    margin: 0; max-height: 160px; overflow: auto; padding: 10px; border-radius: 8px;
    background: #070709; border: 1px solid rgba(244,63,94,0.45); color: #fecdd3;
    font-family: var(--mono); font-size: 11px; white-space: pre-wrap; display: none;
  }
  .toggle-line { display: flex; align-items: center; justify-content: space-between; font-size: 12px; color: var(--muted); }
</style>
</head>
<body>
<header>
  <div class="brand">
    <img src="/icon.svg" alt="RapidPrototyper" />
    <div>
      <h1>RapidPrototyper 3D Studio</h1>
      <small>Dell Pro Precision GB10 · 0 Cloud Credits · Bambu Lab P2S LAN</small>
    </div>
  </div>
  <div class="pills">
    <span class="pill cyan" id="modeBadge">MODE: SIM</span>
    <span class="pill green" id="dfmBadge">DFM 5/5 PASS</span>
    <span class="pill" id="voiceBadge">VOICE: LOCAL</span>
  </div>
</header>

<main>
  <!-- Column 1: 3D Viewport & Part Selector -->
  <section class="card">
    <div class="card-title">
      <span>Live 3D Watertight STL Viewport</span>
      <span id="bboxLabel" style="font-family:var(--mono);color:var(--accent);">180 × 120 × 28 mm</span>
    </div>

    <div class="part-tabs">
      <button class="part-tab active" data-part="datacenter_taskboard">3×SFP+3×SC Taskboard</button>
      <button class="part-tab" data-part="zed_camera_mount">ZED X Nano Mount</button>
      <button class="part-tab" data-part="rebot_gripper_finger">reBot Gripper Finger</button>
    </div>

    <div class="viewport-wrap">
      <canvas id="viewer"></canvas>
      <div id="blueprintBox"><img id="blueprintImg" alt="4-View Engineering Blueprint" /></div>
      <div class="view-toolbar">
        <div class="group">
          <button class="mini-btn active" id="btnShaded">Shaded</button>
          <button class="mini-btn" id="btnWire">Wireframe</button>
          <button class="mini-btn" id="btnBlueprint">2D Blueprint</button>
        </div>
        <div class="group">
          <button class="mini-btn" onclick="setCamera(0.68,0.52)">Iso</button>
          <button class="mini-btn" onclick="setCamera(0.0,1.55)">Top</button>
          <button class="mini-btn" onclick="setCamera(0.0,0.05)">Front</button>
        </div>
      </div>
      <div class="viewport-hud">
        <span id="meshHud">Loading watertight mesh...</span>
        <span>Drag: Orbit · Wheel/Pinch: Zoom</span>
      </div>
    </div>

    <div class="download-row">
      <a href="/api/mesh.stl" download>Download .STL</a>
      <a href="/api/mesh.step" download>Download .STEP</a>
      <a href="/api/blueprint.svg" target="_blank">Open 4-View .SVG</a>
      <a href="/api/job.gcode.3mf" download>Download .GCODE.3MF</a>
    </div>
  </section>

  <!-- Column 2: Conversational Voice + Live Parametric Sliders -->
  <section class="card">
    <div class="card-title">
      <span>Conversational Voice &amp; Parametric CAD</span>
      <label style="font-size:11px;display:flex;align-items:center;gap:5px;text-transform:none;cursor:pointer;">
        <input type="checkbox" id="ttsToggle" checked /> Spoken TTS
      </label>
    </div>

    <div class="voice-box">
      <button class="btn primary mic-btn" id="micBtn" title="Push-to-Talk Voice">Mic</button>
      <input id="voiceInput" type="text" placeholder="e.g. Make SFP clearance 0.35 mm & add 4 M4 tabs" />
      <button class="btn" id="sendVoiceBtn">Run</button>
    </div>

    <div class="chips">
      <button class="chip" data-prompt="Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs">0.35mm + 4 M4 tabs</button>
      <button class="chip" data-prompt="Inject defect">Inject v1 Defect</button>
      <button class="chip" data-prompt="Auto-repair DFM issues">Auto-Repair DFM</button>
      <button class="chip" data-prompt="Switch to ZED X Nano camera mount with 25 degree tilt">ZED X Nano 25°</button>
      <button class="chip" data-prompt="Build reBot gripper finger with 9 grip teeth">reBot Finger 9T</button>
    </div>

    <div class="chat-log" id="chatLog"></div>

    <div class="card-title" style="margin-top:4px;"><span>Live Named Parameters</span></div>
    <div class="slider-group" id="sliderGroup">
      <div class="slider-row" data-param="sfp_bays">
        <div class="slider-head"><span>sfp_bays (13.9×9.2 mm cages)</span><span id="val_sfp_bays">3</span></div>
        <input type="range" id="sl_sfp_bays" min="1" max="6" step="1" value="3" />
      </div>
      <div class="slider-row" data-param="sc_bays">
        <div class="slider-head"><span>sc_bays (9.4×9.4 mm keyed)</span><span id="val_sc_bays">3</span></div>
        <input type="range" id="sl_sc_bays" min="1" max="6" step="1" value="3" />
      </div>
      <div class="slider-row" data-param="clearance_mm">
        <div class="slider-head"><span>clearance_mm (FDM slip fit)</span><span id="val_clearance_mm">0.30 mm</span></div>
        <input type="range" id="sl_clearance_mm" min="0.05" max="0.60" step="0.05" value="0.30" />
      </div>
      <div class="slider-row" data-param="wall_mm">
        <div class="slider-head"><span>wall_mm (min 1.6 mm / 0.4 nozzle)</span><span id="val_wall_mm">2.40 mm</span></div>
        <input type="range" id="sl_wall_mm" min="0.80" max="5.00" step="0.10" value="2.40" />
      </div>
      <div class="slider-row" data-param="tilt_deg">
        <div class="slider-head"><span>tilt_deg (overhang threshold 45°)</span><span id="val_tilt_deg">0.0°</span></div>
        <input type="range" id="sl_tilt_deg" min="0" max="60" step="1" value="0" />
      </div>
      <div class="slider-row" data-param="clamp_tabs">
        <div class="slider-head"><span>clamp_tabs (M4 workbench tabs)</span><span id="val_clamp_tabs">4</span></div>
        <input type="range" id="sl_clamp_tabs" min="2" max="6" step="2" value="4" />
      </div>
    </div>
  </section>

  <!-- Column 3: 5-Point DFM Scorecard + Slicer + Bambu P2S Safety Gate -->
  <section class="card">
    <div class="card-title">
      <span>5-Point Deterministic FDM DFM</span>
      <span id="dfmScoreText" style="font-family:var(--mono);color:var(--green);">5/5 PASS</span>
    </div>

    <div class="dfm-list" id="dfmList"></div>
    <div class="hint-box" id="hintBox" style="display:none;"></div>

    <div class="btn-row">
      <button class="btn warn" id="btnInjectDefect">Inject v1 Defect</button>
      <button class="btn primary" id="btnAutoRepair">Auto-Repair to 5/5</button>
    </div>

    <div class="card-title" style="margin-top:6px;">
      <span>Local Bambu Lab P2S Slicer &amp; Dispatch</span>
      <span id="slicerEngine" style="font-family:var(--mono);font-size:11px;">builtin-p2s</span>
    </div>

    <div class="stat-grid">
      <div class="stat"><label>Layers (0.20mm)</label><strong id="stLayers">140</strong></div>
      <div class="stat"><label>Filament Mass</label><strong id="stMass">117.4 g</strong></div>
      <div class="stat"><label>P2S Print Time</label><strong id="stTime">164.9 min</strong></div>
      <div class="stat"><label>Est. Cost (PLA)</label><strong id="stCost">$2.35</strong></div>
    </div>

    <label class="confirm-row">
      <input type="checkbox" id="confirmPrintChk" />
      <span><strong>Safety Gate:</strong> Confirm DFM &amp; bed clearance before dispatching to Bambu P2S</span>
    </label>

    <button class="btn ok" id="btnDispatch" disabled>Confirm Print to Bambu Lab P2S</button>

    <div class="card-title" style="margin-top:6px;">
      <span>Live Telemetry &amp; Fault Watch</span>
      <span class="pill" id="printerStateBadge">IDLE</span>
    </div>

    <div class="stat-grid">
      <div class="stat"><label>Nozzle Temp</label><strong id="stNozzle">28.4 °C</strong></div>
      <div class="stat"><label>PEI Bed Temp</label><strong id="stBed">25.1 °C</strong></div>
      <div class="stat"><label>Layer Progress</label><strong id="stLayerProg">0 / 140</strong></div>
      <div class="stat"><label>Extruder Flow</label><strong id="stFlow">100%</strong></div>
    </div>
    <div class="progress-bar"><div class="progress-fill" id="progFill"></div></div>

    <div class="btn-row">
      <button class="btn" onclick="triggerWatch('none')">Poll / Step</button>
      <button class="btn danger" onclick="triggerWatch('thermal-drift')">Sim Thermal Drift</button>
      <button class="btn danger" onclick="triggerWatch('extrusion-stall')">Sim Extrusion Stall</button>
      <button class="btn warn" onclick="triggerPause()">Safe Pause</button>
    </div>

    <pre class="qa-box" id="qaBox"></pre>
  </section>
</main>

<script>
if ('serviceWorker' in navigator) { navigator.serviceWorker.register('/sw.js').catch(() => {}); }

let state = null;
let meshData = null;
let renderMode = 'shaded';
let camYaw = 0.68, camPitch = 0.52, camZoom = 1.05;
let dragging = false, lastX = 0, lastY = 0, pinchDist = 0;

const canvas = document.getElementById('viewer');
const ctx = canvas.getContext('2d');

function setCamera(yaw, pitch) { camYaw = yaw; camPitch = pitch; draw3D(); }

function resizeCanvas() {
  const rect = canvas.parentElement.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = Math.max(300, Math.floor(rect.width * dpr));
  canvas.height = Math.max(240, Math.floor(rect.height * dpr));
  draw3D();
}
window.addEventListener('resize', resizeCanvas);

canvas.addEventListener('pointerdown', (e) => { dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener('pointermove', (e) => {
  if (!dragging) return;
  camYaw -= (e.clientX - lastX) * 0.01;
  camPitch = Math.max(-1.45, Math.min(1.56, camPitch + (e.clientY - lastY) * 0.01));
  lastX = e.clientX; lastY = e.clientY;
  draw3D();
});
canvas.addEventListener('pointerup', () => { dragging = false; });
canvas.addEventListener('wheel', (e) => {
  e.preventDefault();
  camZoom = Math.max(0.4, Math.min(3.0, camZoom * (e.deltaY > 0 ? 0.92 : 1.08)));
  draw3D();
}, { passive: false });
canvas.addEventListener('touchstart', (e) => {
  if (e.touches.length === 2) {
    dragging = false;
    pinchDist = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
  }
}, { passive: true });
canvas.addEventListener('touchmove', (e) => {
  if (e.touches.length === 2) {
    const d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
    if (pinchDist > 0) camZoom = Math.max(0.4, Math.min(3.0, camZoom * (d / pinchDist)));
    pinchDist = d; draw3D();
  }
}, { passive: true });

function draw3D() {
  if (!ctx || !meshData) return;
  const w = canvas.width, h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const box = meshData.stats.bbox_mm;
  const cx = (box.min[0] + box.max[0]) * 0.5;
  const cy = (box.min[1] + box.max[1]) * 0.5;
  const cz = (box.min[2] + box.max[2]) * 0.5;
  const maxDim = Math.max(box.x_mm, box.y_mm, box.z_mm, 40);
  const scale = (Math.min(w, h) * 0.62 * camZoom) / maxDim;
  const cyaw = Math.cos(camYaw), syaw = Math.sin(camYaw);
  const cp = Math.cos(camPitch), sp = Math.sin(camPitch);

  function project(x, y, z) {
    const dx = x - cx, dy = y - cy, dz = z - cz;
    const x1 = dx * cyaw - dy * syaw;
    const y1 = dx * syaw + dy * cyaw;
    const y2 = y1 * sp + dz * cp;
    const z2 = y1 * cp - dz * sp;
    const persp = 1.0 / (1.0 + z2 / (maxDim * 5.2));
    return [w * 0.5 + x1 * scale * persp, h * 0.52 - y2 * scale * persp, z2];
  }

  // Draw Bambu Lab P2S 256x256 mm build plate reference grid
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.10)';
  ctx.lineWidth = 1;
  const halfPlate = Math.max(maxDim * 0.85, 110);
  const step = 20;
  ctx.beginPath();
  for (let g = -halfPlate; g <= halfPlate; g += step) {
    let a = project(cx + g, cy - halfPlate, box.min[2]);
    let b = project(cx + g, cy + halfPlate, box.min[2]);
    ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]);
    a = project(cx - halfPlate, cy + g, box.min[2]);
    b = project(cx + halfPlate, cy + g, box.min[2]);
    ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]);
  }
  ctx.stroke();

  const verts = meshData.vertices;
  const projVerts = new Array(verts.length);
  for (let i = 0; i < verts.length; i++) {
    const v = verts[i];
    projVerts[i] = project(v[0], v[1], v[2]);
  }

  if (renderMode === 'shaded' && meshData.polygons) {
    const polys = meshData.polygons;
    const drawList = [];
    const lx = 0.42, ly = -0.55, lz = 0.72;
    for (let i = 0; i < polys.length; i++) {
      const p = polys[i];
      const v0 = verts[p[0]], v1 = verts[p[1]], v2 = verts[p[2]];
      const ux = v1[0]-v0[0], uy = v1[1]-v0[1], uz = v1[2]-v0[2];
      const wx = v2[0]-v0[0], wy = v2[1]-v0[1], wz = v2[2]-v0[2];
      const nx = uy*wz - uz*wy, ny = uz*wx - ux*wz, nz = ux*wy - uy*wx;
      const nlen = Math.hypot(nx, ny, nz) || 1;
      const shade = Math.max(0.18, Math.min(1.0, 0.36 + 0.64 * Math.abs((nx*lx + ny*ly + nz*lz) / nlen)));
      let zAvg = 0;
      for (let k = 0; k < p.length; k++) zAvg += projVerts[p[k]][2];
      zAvg /= p.length;
      drawList.push([zAvg, p, shade]);
    }
    drawList.sort((a, b) => b[0] - a[0]);

    const dfmOk = state && state.dfm && state.dfm.passed;
    for (let i = 0; i < drawList.length; i++) {
      const p = drawList[i][1];
      const sh = drawList[i][2];
      ctx.beginPath();
      const first = projVerts[p[0]];
      ctx.moveTo(first[0], first[1]);
      for (let k = 1; k < p.length; k++) ctx.lineTo(projVerts[p[k]][0], projVerts[p[k]][1]);
      ctx.closePath();
      if (dfmOk) {
        const r = Math.round(14 + 42 * sh), g = Math.round(52 + 128 * sh), b = Math.round(80 + 162 * sh);
        ctx.fillStyle = `rgb(${r},${g},${b})`;
      } else {
        const r = Math.round(95 + 135 * sh), g = Math.round(35 + 45 * sh), b = Math.round(48 + 52 * sh);
        ctx.fillStyle = `rgb(${r},${g},${b})`;
      }
      ctx.fill();
    }
  }

  // Crisp CAD feature edges
  const edges = meshData.feature_edges || [];
  ctx.strokeStyle = renderMode === 'wire' ? '#38BDF8' : 'rgba(186, 230, 253, 0.55)';
  ctx.lineWidth = renderMode === 'wire' ? 1.5 : 0.9;
  ctx.beginPath();
  for (let i = 0; i < edges.length; i++) {
    const e = edges[i];
    const p0 = project(e[0], e[1], e[2]);
    const p1 = project(e[3], e[4], e[5]);
    ctx.moveTo(p0[0], p0[1]);
    ctx.lineTo(p1[0], p1[1]);
  }
  ctx.stroke();
}

async function fetchMesh() {
  const res = await fetch('/api/mesh.json?t=' + Date.now());
  meshData = await res.json();
  const s = meshData.stats;
  document.getElementById('meshHud').textContent =
    `${s.triangles} tris · ${s.volume_cm3} cm³ · ${s.is_watertight ? 'Watertight' : 'Open'}`;
  document.getElementById('bboxLabel').textContent =
    `${s.bbox_mm.x_mm} × ${s.bbox_mm.y_mm} × ${s.bbox_mm.z_mm} mm`;
  document.getElementById('blueprintImg').src = '/api/blueprint.svg?t=' + Date.now();
  resizeCanvas();
}

function speakIfEnabled(text) {
  if (!text || !document.getElementById('ttsToggle').checked) return;
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.rate = 1.05;
    window.speechSynthesis.speak(u);
  }
}

function renderState(s) {
  state = s;
  document.getElementById('modeBadge').textContent = `MODE: ${s.mode.toUpperCase()}`;
  document.getElementById('voiceBadge').textContent = `ASR: ${s.voice_backends.asr_backend.split(' ')[0].toUpperCase()}`;

  document.querySelectorAll('.part-tab').forEach(btn => {
    btn.classList.toggle('active', btn.dataset.part === s.part);
  });

  // Update parametric sliders visibility & values
  const p = s.params || {};
  const sliderMeta = [
    ['sfp_bays', v => `${v}`],
    ['sc_bays', v => `${v}`],
    ['clearance_mm', v => `${Number(v).toFixed(2)} mm`],
    ['wall_mm', v => `${Number(v).toFixed(2)} mm`],
    ['tilt_deg', v => `${Number(v).toFixed(1)}°`],
    ['clamp_tabs', v => `${v}`],
  ];
  sliderMeta.forEach(([k, fmt]) => {
    const row = document.querySelector(`.slider-row[data-param="${k}"]`);
    if (!row) return;
    if (k in p) {
      row.style.display = 'flex';
      document.getElementById('sl_' + k).value = p[k];
      document.getElementById('val_' + k).textContent = fmt(p[k]);
    } else {
      row.style.display = 'none';
    }
  });

  // DFM scorecard
  const dfm = s.dfm || {};
  const pass = Boolean(dfm.passed);
  const badge = document.getElementById('dfmBadge');
  badge.textContent = `DFM ${dfm.score || '0/5'} ${pass ? 'PASS' : 'FAIL'}`;
  badge.className = `pill ${pass ? 'green' : 'red'}`;
  const scoreTxt = document.getElementById('dfmScoreText');
  scoreTxt.textContent = `${dfm.score || '0/5'} ${pass ? 'PASS' : 'FAIL'}`;
  scoreTxt.style.color = pass ? 'var(--green)' : 'var(--red)';

  const list = document.getElementById('dfmList');
  list.innerHTML = '';
  (dfm.checks || []).forEach(c => {
    const div = document.createElement('div');
    div.className = `dfm-item ${c.passed ? 'pass' : 'fail'}`;
    div.innerHTML = `<div><div class="dfm-name">${c.name}</div><div class="dfm-meta">${c.measured}</div></div>` +
      `<span class="pill ${c.passed ? 'green' : 'red'}">${c.passed ? 'PASS' : 'FAIL'}</span>`;
    list.appendChild(div);
  });

  const hintBox = document.getElementById('hintBox');
  const hints = dfm.fix_hints || [];
  if (hints.length) {
    hintBox.style.display = 'block';
    hintBox.innerHTML = hints.map(h => `FIX ${h.parameter}: ${h.current} → ${h.recommended} (${h.reason})`).join('<br/>');
  } else {
    hintBox.style.display = 'none';
  }

  // Slicer stats
  const sl = s.slice || {};
  document.getElementById('slicerEngine').textContent = sl.slicer_engine || 'builtin-p2s';
  document.getElementById('stLayers').textContent = sl.layer_count || 0;
  document.getElementById('stMass').textContent = `${sl.filament_mass_g || 0} g`;
  document.getElementById('stTime').textContent = `${sl.estimated_print_min || 0} min`;
  document.getElementById('stCost').textContent = `$${(sl.estimated_cost_usd || 0).toFixed(2)}`;

  // Printer telemetry
  const pr = s.printer || {};
  const pst = document.getElementById('printerStateBadge');
  pst.textContent = pr.gcode_state || 'IDLE';
  pst.className = 'pill ' + (pr.gcode_state === 'PAUSE' ? 'red' : pr.gcode_state === 'RUNNING' ? 'cyan' : 'green');
  document.getElementById('stNozzle').textContent = `${Number(pr.nozzle_temp_c || 0).toFixed(1)} °C`;
  document.getElementById('stBed').textContent = `${Number(pr.bed_temp_c || 0).toFixed(1)} °C`;
  document.getElementById('stLayerProg').textContent = `${pr.layer_num || 0} / ${pr.total_layers || 0}`;
  document.getElementById('stFlow').textContent = `${Math.round(pr.flow_rate_pct || 100)}%`;
  document.getElementById('progFill').style.width = `${pr.progress_pct || 0}%`;

  const qaBox = document.getElementById('qaBox');
  if (s.qa_report_md && pr.gcode_state === 'PAUSE') {
    qaBox.style.display = 'block';
    qaBox.textContent = s.qa_report_md;
  } else {
    qaBox.style.display = 'none';
  }

  // Chat log
  const log = document.getElementById('chatLog');
  log.innerHTML = '';
  (s.chat_log || []).forEach(m => {
    const d = document.createElement('div');
    d.className = `msg ${m.role}`;
    d.textContent = (m.role === 'user' ? 'You: ' : m.role === 'assistant' ? 'Studio: ' : '') + m.text;
    log.appendChild(d);
  });
  log.scrollTop = log.scrollHeight;
}

async function apiPost(url, body) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body || {}),
  });
  return res.json();
}

let sliderTimer = null;
function onSliderInput() {
  const overrides = {};
  ['sfp_bays', 'sc_bays', 'clearance_mm', 'wall_mm', 'tilt_deg', 'clamp_tabs'].forEach(k => {
    const row = document.querySelector(`.slider-row[data-param="${k}"]`);
    if (row && row.style.display !== 'none') {
      const val = Number(document.getElementById('sl_' + k).value);
      overrides[k] = val;
      document.getElementById('val_' + k).textContent =
        k.endsWith('_mm') ? `${val.toFixed(2)} mm` : k.endsWith('_deg') ? `${val.toFixed(1)}°` : `${val}`;
    }
  });
  clearTimeout(sliderTimer);
  sliderTimer = setTimeout(async () => {
    const s = await apiPost('/api/generate', { part: state.part, overrides });
    renderState(s);
    await fetchMesh();
  }, 90);
}
document.querySelectorAll('#sliderGroup input[type="range"]').forEach(el => el.addEventListener('input', onSliderInput));

document.querySelectorAll('.part-tab').forEach(btn => {
  btn.addEventListener('click', async () => {
    const s = await apiPost('/api/generate', { part: btn.dataset.part, overrides: {} });
    renderState(s);
    await fetchMesh();
  });
});

document.getElementById('btnShaded').onclick = () => {
  renderMode = 'shaded';
  document.getElementById('blueprintBox').style.display = 'none';
  document.getElementById('btnShaded').classList.add('active');
  document.getElementById('btnWire').classList.remove('active');
  document.getElementById('btnBlueprint').classList.remove('active');
  draw3D();
};
document.getElementById('btnWire').onclick = () => {
  renderMode = 'wire';
  document.getElementById('blueprintBox').style.display = 'none';
  document.getElementById('btnWire').classList.add('active');
  document.getElementById('btnShaded').classList.remove('active');
  document.getElementById('btnBlueprint').classList.remove('active');
  draw3D();
};
document.getElementById('btnBlueprint').onclick = () => {
  document.getElementById('blueprintBox').style.display = 'block';
  document.getElementById('btnBlueprint').classList.add('active');
  document.getElementById('btnShaded').classList.remove('active');
  document.getElementById('btnWire').classList.remove('active');
};

document.getElementById('btnInjectDefect').onclick = async () => {
  const s = await apiPost('/api/generate', { part: state.part, preset: 'defect', overrides: {} });
  renderState(s);
  await fetchMesh();
};
document.getElementById('btnAutoRepair').onclick = async () => {
  const s = await apiPost('/api/auto-repair', {});
  renderState(s);
  await fetchMesh();
  speakIfEnabled(`Auto repair complete. DFM is now ${s.dfm.score}.`);
};

async function sendVoicePrompt(text) {
  if (!text || !text.trim()) return;
  const s = await apiPost('/api/voice', { text: text.trim() });
  renderState(s);
  await fetchMesh();
  speakIfEnabled(s.spoken_reply);
}
document.getElementById('sendVoiceBtn').onclick = () => {
  const inp = document.getElementById('voiceInput');
  sendVoicePrompt(inp.value);
  inp.value = '';
};
document.getElementById('voiceInput').addEventListener('keydown', (e) => {
  if (e.key === 'Enter') document.getElementById('sendVoiceBtn').click();
});
document.querySelectorAll('.chip').forEach(ch => {
  ch.onclick = () => sendVoicePrompt(ch.dataset.prompt);
});

// Browser Web Speech Push-to-Talk
const micBtn = document.getElementById('micBtn');
const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRec) {
  const rec = new SpeechRec();
  rec.lang = 'en-US'; rec.interimResults = false; rec.maxAlternatives = 1;
  micBtn.onclick = () => {
    micBtn.classList.add('listening'); micBtn.textContent = '...';
    try { rec.start(); } catch (_) {}
  };
  rec.onresult = (ev) => {
    const transcript = ev.results[0][0].transcript;
    document.getElementById('voiceInput').value = transcript;
    sendVoicePrompt(transcript);
  };
  rec.onend = () => { micBtn.classList.remove('listening'); micBtn.textContent = 'Mic'; };
} else {
  micBtn.onclick = () => {
    document.getElementById('voiceInput').focus();
    alert('Browser SpeechRecognition unavailable on this browser/HTTP context. Type a command or tap a quick prompt chip.');
  };
}

document.getElementById('confirmPrintChk').addEventListener('change', (e) => {
  document.getElementById('btnDispatch').disabled = !e.target.checked;
});
document.getElementById('btnDispatch').onclick = async () => {
  const res = await apiPost('/api/dispatch', { confirm: document.getElementById('confirmPrintChk').checked });
  renderState(res.state);
  speakIfEnabled(res.summary);
};
async function triggerWatch(fault) {
  const res = await apiPost('/api/watch', { inject_fault: fault });
  renderState(res.state);
  if (fault !== 'none') speakIfEnabled(res.summary);
}
async function triggerPause() {
  const res = await apiPost('/api/pause', {});
  renderState(res.state);
}

(async function init() {
  const res = await fetch('/api/state');
  renderState(await res.json());
  await fetchMesh();
})();
</script>
</body>
</html>
"""


def make_handler(studio: StudioState) -> type[BaseHTTPRequestHandler]:
    """Build an HTTP request handler class bound to a ``StudioState`` instance."""

    class StudioHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_bytes(self, data: bytes, content_type: str, status: int = 200, filename: str | None = None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            if filename:
                self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.end_headers()
            self.wfile.write(data)

        def _send_json(self, payload: dict[str, Any], status: int = 200) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self._send_bytes(raw, "application/json; charset=utf-8", status=status)

        def _read_json(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0:
                return {}
            body = self.rfile.read(length).decode("utf-8", errors="ignore")
            try:
                data = json.loads(body)
                return data if isinstance(data, dict) else {}
            except Exception:
                return {}

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path).path
            if parsed in ("/", "/index.html"):
                self._send_bytes(INDEX_HTML.encode("utf-8"), "text/html; charset=utf-8")
            elif parsed == "/manifest.json":
                self._send_json(MANIFEST_JSON)
            elif parsed == "/sw.js":
                self._send_bytes(SW_JS.encode("utf-8"), "application/javascript; charset=utf-8")
            elif parsed == "/icon.svg":
                self._send_bytes(ICON_SVG.encode("utf-8"), "image/svg+xml")
            elif parsed == "/api/state":
                self._send_json(studio.snapshot())
            elif parsed == "/api/mesh.json":
                with studio.lock:
                    payload = studio.mesh.to_viewer_json() if studio.mesh else {}
                self._send_json(payload)
            elif parsed == "/api/mesh.stl":
                stl_p = Path(studio.artifacts.get("stl", ""))
                if stl_p.is_file():
                    self._send_bytes(stl_p.read_bytes(), "model/stl", filename=stl_p.name)
                else:
                    self._send_json({"error": "STL not ready"}, status=HTTPStatus.NOT_FOUND)
            elif parsed == "/api/mesh.step":
                step_p = Path(studio.artifacts.get("step", ""))
                if step_p.is_file():
                    self._send_bytes(step_p.read_bytes(), "application/step", filename=step_p.name)
                else:
                    self._send_json({"error": "STEP not ready"}, status=HTTPStatus.NOT_FOUND)
            elif parsed == "/api/blueprint.svg":
                svg_p = Path(studio.artifacts.get("svg", ""))
                if svg_p.is_file():
                    self._send_bytes(svg_p.read_bytes(), "image/svg+xml")
                else:
                    self._send_json({"error": "Blueprint not ready"}, status=HTTPStatus.NOT_FOUND)
            elif parsed == "/api/job.gcode.3mf":
                mf_p = Path(studio.slice_manifest.get("gcode_3mf_path", ""))
                if mf_p.is_file():
                    self._send_bytes(mf_p.read_bytes(), "application/octet-stream", filename=mf_p.name)
                else:
                    self._send_json({"error": "3MF not ready"}, status=HTTPStatus.NOT_FOUND)
            else:
                self._send_json({"error": f"Unknown route: {parsed}"}, status=HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path).path
            body = self._read_json()
            if parsed == "/api/generate":
                snap = studio.rebuild(
                    part=body.get("part"),
                    overrides=body.get("overrides"),
                    preset=str(body.get("preset", "nominal")),
                )
                self._send_json(snap)
            elif parsed == "/api/auto-repair":
                self._send_json(studio.run_repair())
            elif parsed == "/api/voice":
                self._send_json(
                    studio.handle_voice(
                        text=str(body.get("text", "")),
                        local_tts=bool(body.get("local_tts", False)),
                    )
                )
            elif parsed == "/api/dispatch":
                self._send_json(
                    studio.handle_dispatch(
                        confirm=bool(body.get("confirm", False)),
                        mode=body.get("mode"),
                    )
                )
            elif parsed == "/api/watch":
                self._send_json(
                    studio.handle_watch(
                        inject_fault=str(body.get("inject_fault", "none")),
                        mode=body.get("mode"),
                    )
                )
            elif parsed == "/api/pause":
                self._send_json(studio.handle_pause(mode=body.get("mode")))
            else:
                self._send_json({"error": f"Unknown route: {parsed}"}, status=HTTPStatus.NOT_FOUND)

    return StudioHandler


def create_server(
    host: str = "0.0.0.0",
    port: int = 8080,
    out_dir: str | Path = "outputs",
    mode: str = "sim",
) -> tuple[ThreadingHTTPServer, StudioState]:
    """Instantiate a configured ``ThreadingHTTPServer`` without blocking."""
    studio = StudioState(out_dir=out_dir, mode=mode)
    server = ThreadingHTTPServer((host, port), make_handler(studio))
    return server, studio


def serve_studio(
    host: str = "0.0.0.0",
    port: int = 8080,
    out_dir: str | Path = "outputs",
    mode: str = "sim",
) -> None:
    """Start the RapidPrototyper air-gapped 3D PWA Web Studio until interrupted."""
    server, _studio = create_server(host=host, port=port, out_dir=out_dir, mode=mode)
    lan_ip = _detect_lan_ip()
    print(
        json.dumps(
            {
                "project": "rapidprototyper",
                "command": "serve",
                "mode": mode,
                "status": "listening",
                "urls": {
                    "local": f"http://localhost:{port}",
                    "lan_mobile_pwa": f"http://{lan_ip}:{port}",
                },
                "cloud_credits_used": 0,
            },
            indent=2,
        ),
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
