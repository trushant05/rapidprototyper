# Overview

> Voice-driven, air-gapped parametric CAD, 5-point STL DFM auto-repair, mobile 3D PWA Studio, and LAN-Only Bambu Lab P2S orchestration on Dell Pro Precision GB10.

```{margin} Zero-Cloud Architecture
Every layer — local 27B reasoning, watertight CAD meshing, STL DFM inspection, P2S slicing, voice ASR/TTS, 3D PWA rendering, and Bambu LAN MQTTS/FTPS transport — runs strictly on-premise with **0 cloud credits** and **0 external network calls**.
```

## Problem Statement

Robotics, optics, and hardware prototyping engineers iterate constantly on precision mechanical fixtures — camera mounts, custom gripper fingers, and datacenter transceiver test jigs — yet existing toolchains suffer from three friction points:

1. **Fragmented Cloud-Tethered Tooling:** Traditional voice assistants, cloud CAD platforms, and vendor printer clouds upload proprietary CAD geometry and shop-floor telemetry off-site, violating air-gapped R&D and enterprise lab policies.
2. **Silent Print Failures From Unchecked Geometry:** Thin walls (`< 1.6 mm` on a `0.4 mm` nozzle), tight FDM mating tolerances (`0.05 mm` fusing SFP/SC sockets), or steep unsupported overhangs (`> 45°`) are rarely caught until hours of filament have already been wasted.
3. **Unmonitored Print Runs & Unsafe Agent Loops:** Autonomous AI agents controlling physical 3D printers require strict human-in-the-loop confirmation before energizing heaters or moving axes, plus closed-loop thermal/extrusion monitoring that can pause safely on anomalies.

## How RapidPrototyper Solves It

- **Conversational Local-First CAD (`< 10 ms`):** Converts natural-language requests (*"Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs"*) into strictly watertight binary `.stl`, ISO-10303-21 `.step`, `.obj`, and 4-view `.svg` blueprints via `cad_engine.py` (or optional `build123d`).
- **Deterministic 5-Point STL DFM & Auto-Repair:** Parses generated `.stl` triangles from disk to audit manifold integrity, Bambu Lab P2S `256 × 256 × 256 mm` envelope fit, ray-slab wall thickness (`>= 1.6 mm`) & clearance (`>= 0.20 mm`), `> 45°` overhang area, and first-layer PEI bed stability — emitting structured `fix_hints` and automatically repairing `v1 FAIL → v2 5/5 PASS`.
- **Flagship Datacenter Optics Taskboard:** Ships a parametric **3×SFP (`13.9 × 9.2 mm`) + 3×SC (`9.4 × 9.4 mm` keyed) AI-for-Industry Taskboard** (`180 × 120 × 28 mm`) with a 6-slot transceiver staging rail, 4 corner optical fiducial pads, and M4 workbench clamp tabs, alongside `zed_camera_mount` and `rebot_gripper_finger`.
- **Mobile-First Air-Gapped 3D PWA Studio:** Engineers walk up to the printer with a phone or tablet on local Wi-Fi, inspect the live 3D STL in an HTML5 Canvas viewer, tweak sliders or speak edits via push-to-talk, and confirm print dispatch with one tap.
- **Guarded Bambu Lab P2S LAN-Only Execution:** Communicates exclusively over local **FTPS `:990`** and **MQTTS `:8883`** (`bblp` + `BAMBU_ACCESS_CODE`), enforcing `--confirm` before printing and writing `outputs/qa_report.md` upon autonomous fault pause.

:::{admonition} Dual Execution Modes (`--mode sim` & `--mode hardware`)
:class: tip

Always verify geometry, DFM repair, slicing, and fault-pause behavior using `bash scripts/smoke_test.sh` (`--mode sim`) before enabling `--mode hardware --confirm` against a physical Bambu Lab P2S.
:::

## Measured Engineering Benchmarks

All values below were measured directly on the flagship `datacenter_taskboard` (`180.0 × 120.0 × 28.0 mm`) and companion parts during local verification:

| Metric | Target / Constraint | Measured Result |
| :--- | :--- | :--- |
| **Target Workstation** | Dell Pro Precision GB10 (128 GB Unified Memory) | Air-gapped local execution |
| **Local Agent Model** | Perplexity Portable Computer (`Qwen 3.8 27B` / `PPLX 27B`) | CLI JSON `< 360 tokens` / call |
| **Cloud Credits / External APIs** | **0** | **0** (0 Bambu Cloud, 0 cloud voice, 0 web CDNs) |
| **Taskboard CAD Generation (`builtin`)** | `< 1000 ms`, 100% watertight | **7.8 ms**, `12,340` tris, `0` open / `0` non-manifold edges |
| **Closed-Loop DFM Auto-Repair (`v1 → v2`)** | Catch thin `0.9 mm` wall & `0.05 mm` clearance | **209.5 ms** (`4/5 FAIL → 5/5 PASS`) |
| **ZED X Nano Overhang Detection (`56° → 25°`)** | Catch `> 45°` sloped overhang on STL normals | **50.5 ms** (`3/5 FAIL [26.7%] → 5/5 PASS [1.16%]`) |
| **Local Bambu P2S Slicing (`0.20 mm` PLA)** | Real `.gcode.3mf` ZIP + manifest | **140 layers**, **117.38 g** (`39.36 m`), **164.9 min** (`$2.35`) |
| **Fault-Watch Autonomous Pause** | Detect `+16.4°C` thermal drift / `18%` stall | Pauses at layer `43/140`, writes `outputs/qa_report.md` |
