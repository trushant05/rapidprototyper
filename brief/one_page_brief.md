# RapidPrototyper — One-Page Hackathon Brief

- **Entry:** #2 — Dell Pro Precision × NVIDIA × Perplexity Portable Computer Hackathon
- **Repository:** https://github.com/trushant05/rapidprototyper
- **Target System:** Dell Pro Precision with NVIDIA GB10 (128 GB Unified Memory) + Bambu Lab P2S (LAN-Only + Developer Mode) + Local Mic/Speaker + Mobile/Desktop Browser (LAN PWA)
- **Local Model & Runtime:** Perplexity Portable Computer (`Qwen 3.8 27B` / `PPLX 27B`), pure-Python watertight CAD (`GridSolid` + optional `build123d`), local `faster-whisper` ASR / `piper` TTS, OrcaSlicer/builtin P2S slicer
- **Off-Device Execution:** **None — 100% air-gapped local · 0 cloud credits · 0 Bambu Cloud · 0 cloud voice APIs**

---

## 1. What It Does

**RapidPrototyper** turns a spoken or typed engineering request into a verified, sliced, print-ready physical part on a **Bambu Lab P2S** in seconds — completely offline. From a phone or desktop browser over local LAN (or directly via **Perplexity Portable Computer** on a Dell Pro Precision GB10), an engineer can say *"Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs"*, watch a real watertight `.stl` / `.step` / 4-view `.svg` blueprint rebuild in `< 10 ms`, automatically catch and heal FDM design violations via a 5-point STL DFM auto-repair loop (`v1 FAIL → v2 5/5 PASS`), slice into `.gcode.3mf`, and dispatch over local LAN **FTPS `:990` + MQTTS `:8883`** behind a mandatory `--confirm` safety gate with autonomous thermal-drift/extrusion-stall pause protection.

Its flagship physical synergy artifact is a compact **3×SFP + 3×SC AI-for-Industry Datacenter Optics Taskboard (`180 × 120 × 28 mm`)** — complete with 3 SFP cages (`13.9 × 9.2 mm` + clearance), 3 keyed SC bulkhead ports (`9.4 × 9.4 mm`), a 6-slot robot pickup staging rail, 4 corner optical fiducial pads, and M4 workbench clamp tabs — alongside parametric generators for a **Stereolabs ZED X Nano angled mount** and a **Seeed reBot Arm textured gripper finger**.

---

## 2. The Problem It Solves & Who It's For

- **Target Users:** Robotics researchers, datacenter hardware/optics technicians, and air-gapped R&D prototyping teams iterating daily on custom fixtures, sensor mounts, gripper fingers, and testbeds.
- **Pain Points Eliminated:** (1) Cloud-tethered CAD, voice, and 3D-printer platforms expose pre-release hardware designs off-site and fail without internet; (2) unchecked thin walls (`< 1.6 mm`), fused FDM connector clearances (`0.05 mm`), and `> 45°` overhangs waste hours of print time; (3) driving physical printers from AI agents without human confirmation or live fault monitoring risks equipment damage.
- **Why Dell Pro Precision GB10 + Local Execution Matters:** Running a 27B model (`Qwen 3.8 27B` / `PPLX 27B`), local voice ASR/TTS, geometric CAD/DFM verification, and local LAN printer orchestration inside **128 GB unified memory** delivers sub-second CAD iteration, zero cloud fees, and complete IP privacy on the lab floor.

---

## 3. Technical Overview

1. **Compact Agent-First CLI (`rapidproto`) & Skill (`skills/rapidprototyper/SKILL.md`):** Emits bounded **131–354 token** JSON responses across 11 subcommands (`status`, `generate`, `build`, `dfm-check`, `auto-repair`, `slice`, `dispatch`, `watch`, `converse`, `serve`, `run`) tailored for 27B local tool calling.
2. **Watertight Parametric CAD Engine (`cad_engine.py`, `parts.py`):** Exact coordinate-plane CSG with automatic pinch-edge repair and orientation-preserving shear/taper transforms guarantees `0` open / `0` non-manifold edges across binary `.stl`, AP214 `.step`, `.obj`, and 4-view `.svg` blueprints (plus optional `build123d` and custom LLM script execution).
3. **5-Point STL DFM & Closed-Loop Auto-Repair (`dfm.py`):** Parses actual binary `.stl` triangles from disk to verify (1) manifold watertightness, (2) Bambu P2S `256³ mm` volume fit, (3) direct ray-slab wall thickness (`>= 1.6 mm`) & mating clearance (`>= 0.20 mm`), (4) `> 45°` overhang normal ratio, and (5) first-layer PEI bed stability — emitting structured `fix_hints` and auto-healing `v1 → v2`.
4. **Local Slicer, Guarded Bambu LAN Driver & Zero-CDN Mobile 3D PWA (`slicer.py`, `bambu_lan.py`, `webapp.py`):** Produces valid ZIP `.gcode.3mf` packages, serves an installable mobile HTML5 Canvas 3D STL Studio over LAN (`:8080`, zero external CDNs), enforces `--confirm` before FTPS `:990` / MQTTS `:8883` dispatch, and triggers autonomous safe `pause` + `outputs/qa_report.md` on thermal drift or extrusion stall.

---

## 4. Measured Results & DFM Auto-Repair Metrics

| Benchmark / Verification Gate | Baseline / Defect (`v1`) | RapidPrototyper (`v2` / Verified) |
| :--- | :--- | :--- |
| **Cloud Credits / External Network Calls** | Cloud CAD + Cloud Voice + Bambu Cloud | **0 cloud credits · 0 external CDNs** |
| **3×SFP + 3×SC Taskboard (`180×120×28 mm`)** | `v1`: `0.90 mm` STL wall, `0.05 mm` clearance → **4/5 FAIL** | `v2`: `2.40 mm` wall (`2.20 mm` STL), `0.30 mm` clearance → **5/5 PASS** (`209.5 ms` loop, `12,340` watertight tris) |
| **ZED X Nano Camera Mount (`tilt_deg`)** | `v1`: `1.00 mm` wall, `56°` tilt (`26.69%` overhang) → **3/5 FAIL** | `v2`: `2.40 mm` wall, `25°` tilt (`1.16%` overhang) → **5/5 PASS** (`50.5 ms` loop) |
| **Seeed reBot Gripper Finger (`7` teeth)** | `v1`: `0.60 mm` STL wall, `0.05 mm` clearance → **4/5 FAIL** | `v2`: `2.40 mm` wall, `0.30 mm` clearance → **5/5 PASS** (`47.3 ms` loop) |
| **Local Bambu Lab P2S Slice (Taskboard, PLA)** | Manual slicer export | **140 layers · 117.38 g (39.36 m) · 164.9 min · \$2.35** (`.gcode.3mf`) |
| **Hardware Safety & Thermal-Drift Fault Watch** | Unchecked print dispatch | `--confirm` blocks unconfirmed HW run; `+16.4 °C` drift pauses at layer `43/140` + writes `qa_report.md` |
| **Automated Verification Suite** | — | **10/10** smoke checks + **16/16** unit tests + **0-warning** Sphinx build |
