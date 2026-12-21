# Implementation Blueprint & Trilogy Context

This page documents the full implementation architecture, hardware protocol specs, and agent handoff details for **RapidPrototyper** (mirrored concisely for coding agents in root `AGENTS.md`).

## Connected Hackathon Trilogy (100% Standalone Repos)

| Entry | Repository | Dell Workstation & Model | Role in Closed-Loop Story |
| :--- | :--- | :--- | :--- |
| **1** | [ReflexGraph](https://github.com/trushant05/reflexgraph) | **Dell Pro Max T2** · RTX PRO 6000 (96 GB) · `PPLX 27B` | Deploys online Real→Sim→Real surgical reflex splicing on the 3×SFP + 3×SC taskboard fabricated here. |
| **2 (This Repo)** | [RapidPrototyper](https://github.com/trushant05/rapidprototyper) | **Dell Pro Precision GB10** (128 GB Unified) · `Qwen 3.8 27B` | Voice-designs, DFM-repairs, slices, and prints custom hardware parts (flagship: 3×SFP + 3×SC taskboard) on Bambu Lab P2S. |
| **3** | [FrameCraft](https://github.com/trushant05/framecraft) | **Dell Pro Max Mobile** · RTX PRO 5000 (24 GB) · `PPLX 27B` | Edits raw CAD, print-bed, and robotics demo clips into `16:9` YouTube & `9:16` Instagram Reels videos locally. |

:::{admonition} Standalone Guarantee
:class: note

**RapidPrototyper** runs 100% standalone on any OS without a physical printer, microphone, or external CAD libraries, generating real watertight `.stl`, `.step`, `.obj`, `.svg`, and `.gcode.3mf` artifacts in `--mode sim`.
:::

## Parametric Part & DFM Engineering Specification

| Part Generator | Dimensions | Key Named Parameters | DFM Repair Demonstration |
| :--- | :--- | :--- | :--- |
| **`datacenter_taskboard`** | `180 × 120 × 28 mm` | `sfp_bays` (3), `sc_bays` (3), `clearance_mm` (0.30), `wall_mm` (2.4), `clamp_tabs` (4) | Catches thin `0.9 mm` wall + tight `0.05 mm` socket clearance (`4/5 FAIL`) → auto-repairs to `5/5 PASS`. |
| **`zed_camera_mount`** | `84 × 52 × 44 mm` | `tilt_deg` (20–25°), `wall_mm` (2.4), `mount_hole_mm` (3.2) | Catches steep `56°` overhang (`26.7%` unsupported faces, `3/5 FAIL`) → repairs tilt/walls to `5/5 PASS`. |
| **`rebot_gripper_finger`** | `68 × 22 × 18 mm` | `wall_mm` (2.4), `clearance_mm` (0.30), `grip_teeth` (7) | Catches thin `0.6 mm` finger wall → repairs to printable stiffness (`5/5 PASS`). |

## Physical Hardware Integration Specification

1. **Bambu Lab P2S LAN-Only + Developer Mode (`drivers/bambu_lan.py`):**
   - Enable **Settings → LAN Only → ON** and **Developer Mode → ON** directly on the P2S touchscreen.
   - Set `BAMBU_HOST`, `BAMBU_SERIAL`, and `BAMBU_ACCESS_CODE` in `.env` (never committed).
   - Uploads `.gcode.3mf` via implicit **FTPS `:990`** (TLS session reuse) and communicates via **MQTTS `:8883`** (`bblp` + Access Code) on `device/{serial}/report` and `device/{serial}/request`.
   - Enforces mandatory `--confirm` on `dispatch --mode hardware` and triggers autonomous `PAUSE` + `outputs/qa_report.md` upon thermal drift (`> 12°C`) or extrusion stall.
2. **Local Conversational Voice Stack (`voice.py`) on Dell GB10 (128 GB):**
   - Pluggable offline ASR (`faster-whisper`) + local TTS (`piper` / `kokoro-onnx` / OS fallback) + deterministic engineering intent parser (`parse_part_intent`).
3. **Optional `build123d` & Local CLI Slicers:**
   - Install `build123d` / `ocp` via `pixi.toml` `hardware` feature (supports `linux-aarch64` on Dell GB10) and optionally place `orca-slicer` or `prusa-slicer` on `PATH` for native G-code slicing.
4. **Separate Web / Mobile PWA Track:**
   - Interactive 3D PWA Studio refinements (`src/rapidprototyper/webapp.py`) are tracked in a dedicated per-repo implementation pass; consult `AGENTS.md` for all invariants and verification commands.
