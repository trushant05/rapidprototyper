---
name: rapidprototyper
description: Air-gapped voice-to-CAD, 5-point STL DFM auto-repair, local Bambu Lab P2S slicing, mobile 3D PWA studio, and LAN-Only print orchestration on Dell Pro Precision GB10 (0 cloud credits).
---

# RapidPrototyper — Perplexity Portable Computer Skill

## Mission
Orchestrate end-to-end mechanical prototyping locally on a **Dell Pro Precision GB10 (128 GB Unified Memory)** running **Qwen 3.8 27B / PPLX 27B** with **0 cloud credits**, **0 Bambu Cloud calls**, and **0 cloud voice APIs**:

1. **Conversational Parametric CAD** (`datacenter_taskboard`, `zed_camera_mount`, `rebot_gripper_finger`, or custom Python scripts).
2. **5-Point Deterministic STL DFM Validation & Closed-Loop Auto-Repair** (`v1 FAIL -> v2 5/5 PASS`).
3. **Local Bambu Lab P2S Slicing** (`.gcode.3mf` + layer/filament/time manifest).
4. **Safety-Gated LAN-Only Dispatch (`--confirm` mandatory)** over local FTPS `:990` + MQTTS `:8883`.
5. **Thermal/Extrusion Fault Watch** with autonomous safe `pause` and `outputs/qa_report.md`.

Every `rapidproto` subcommand returns compact `<450`-token JSON optimized for 27B local tool use.

## Command Playbook (`pixi run rapidproto ...`)

### 1. Inspect Local Readiness (Read-Only)
```bash
pixi run rapidproto status --mode sim
# Or inspect physical Bambu Lab P2S LAN credentials (.env):
pixi run rapidproto status --mode hardware
```

### 2. Generate or Mutate a Parametric Part From Voice / Text
```bash
# Natural-language engineering delta:
pixi run rapidproto converse "Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs"

# Explicit flagship 3xSFP + 3xSC Datacenter Optics Taskboard (180x120x28 mm):
pixi run rapidproto generate --part datacenter_taskboard --sfp-bays 3 --sc-bays 3 --clearance-mm 0.30 --wall-mm 2.4

# Execute custom LLM-authored parametric script defining build(params) -> GridSolid|Mesh:
pixi run rapidproto build outputs/custom_bracket.py
```

### 3. Run 5-Point STL DFM Check & Closed-Loop Auto-Repair
```bash
# Inspect any generated binary/ASCII STL directly:
pixi run rapidproto dfm-check outputs/datacenter_taskboard.stl

# Demonstrate or fix DFM failures automatically (thin walls, tight clearance, >45° overhangs):
pixi run rapidproto auto-repair --part datacenter_taskboard --preset defect --out-dir outputs
```
Check JSON fields: `metrics.v1_score`, `metrics.v2_score`, `metrics.repairs_applied`, `metrics.v2_stl`.

### 4. Slice Locally for Bambu Lab P2S
```bash
pixi run rapidproto slice outputs/datacenter_taskboard_v2_repaired.stl --material PLA --layer-height 0.20 --infill 0.20
```
Review `metrics.layer_count`, `metrics.filament_mass_g`, `metrics.estimated_print_min`, and `metrics.gcode_3mf_path` with the user before dispatching.

### 5. Safety-Gated Dispatch to Bambu Lab P2S (LAN-Only + Developer Mode)
```bash
# Zero-hardware digital twin verification:
pixi run rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode sim

# Physical Bambu Lab P2S (ONLY after explicit user confirmation!):
pixi run rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode hardware --confirm
```

### 6. Monitor Print Telemetry & Autonomous Fault Pause
```bash
# Simulate thermal-drift or extrusion-stall QA pause:
pixi run rapidproto watch --mode sim --inject-fault thermal-drift

# Live MQTTS :8883 watch against physical Bambu P2S:
pixi run rapidproto watch --mode hardware --cycles 5
```

### 7. Launch Mobile-First PWA & Desktop 3D Studio Over LAN
```bash
pixi run serve
# Opens http://localhost:8080 and http://<gb10-lan-ip>:8080 for phones/tablets on local Wi-Fi
```

## Mandatory Safety & Air-Gap Rules
1. **Never pass `--confirm` on `--mode hardware` without explicit human approval** after presenting the 5/5 DFM score, STL bounding box, filament mass, and estimated print time.
2. **Always run `dfm-check` (and `auto-repair` if `< 5/5`) before slicing or dispatching.**
3. **Never touch cloud services**: all CAD, DFM, slicing, ASR/TTS, and Bambu LAN MQTTS `:8883` / FTPS `:990` traffic stay 100% local (`cloud_credits_used: 0`).
4. **Never commit `.env` or print secrets** (`BAMBU_ACCESS_CODE`).
5. **On `paused_on_fault`**, immediately present `outputs/qa_report.md` and ask the operator to inspect the physical build plate before resuming.
