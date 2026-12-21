# AGENTS.md — RapidPrototyper Complete Engineering & Agent Implementation Guide

**RapidPrototyper** (Entry #2 — Dell Pro Precision × NVIDIA × Perplexity Portable Computer Hackathon) is a **voice-driven, 100% air-gapped parametric CAD, 5-point STL DFM auto-repair, local slicer, mobile 3D PWA Studio, and LAN-Only Bambu Lab P2S orchestration stack**.

---

## 1. Mission, Hardware Target & Trilogy Context

| Dimension | Specification |
| :--- | :--- |
| **Target Dell Workstation** | **Dell Pro Precision with GB10** (**128 GB Unified Memory**, `linux-aarch64`) |
| **Local AI Harness (Mandatory)** | **Perplexity Portable Computer** running **`Qwen 3.8 27B`** (or `PPLX 27B`) 100% locally (**0 cloud credits**, **0 Bambu Cloud**, **0 cloud voice APIs**) |
| **Physical Hardware Stack** | **Bambu Lab P2S** (LAN-Only Mode + Developer Mode over local FTPS `:990` & MQTTS `:8883`) + local **Microphone & Speaker** + **Mobile/Tablet Browser over LAN** |
| **Flagship Physical Artifact** | Compact **AI-for-Industry 3×SFP + 3×SC Datacenter Optics Taskboard** (`180 × 120 × 28 mm`) plus `zed_camera_mount` and `rebot_gripper_finger` |
| **Connected Trilogy Role** | Standalone repo #2. Designs and prints the physical 3×SFP + 3×SC taskboard manipulated by [ReflexGraph](https://github.com/trushant05/reflexgraph); print & voice-CAD footage is edited by [FrameCraft](https://github.com/trushant05/framecraft). **Must remain 100% runnable standalone without the other two repos.** |

---

## 2. Repository Map & Implementation Contracts

```text
rapidprototyper/
├── pixi.toml                             # Pixi 0.63 workspace (linux-64, linux-aarch64, osx-arm64, win-64; default/hardware/docs envs)
├── pyproject.toml                        # Console entrypoint `rapidproto = "rapidprototyper.cli:main"`
├── docker/{Dockerfile,docker-compose.yml} # Multi-target `ghcr.io/prefix-dev/pixi:latest` (`runtime` `:8080` + `docs` `:8000`)
├── skills/rapidprototyper/SKILL.md       # Perplexity Portable Computer (`Qwen 3.8 27B`) playbook via `pixi run rapidproto ...`
├── src/rapidprototyper/
│   ├── cad_engine.py                     # Watertight `GridSolid` CSG, binary/ASCII STL, AP214 STEP, OBJ, 4-view SVG blueprint, custom script runner
│   ├── parts.py                          # Parametric generators (`datacenter_taskboard`, `zed_camera_mount`, `rebot_gripper_finger`) + optional `build123d` bridge
│   ├── dfm.py                            # 5-point direct STL validator (manifold, P2S 256³ fit, ray-slab wall + clearance, >45° overhang, bed contact) & `v1 -> v2` auto-repair
│   ├── slicer.py                         # Local `orca-slicer` / `prusa-slicer` wrapper + deterministic `builtin-p2s` ZIP `.gcode.3mf` slicer
│   ├── voice.py                          # Offline `faster-whisper` ASR, local TTS (`piper`/`kokoro-onnx`/`say`/`espeak-ng`), deterministic intent parser
│   ├── core.py                           # Workflow orchestrator & `--confirm` safety gate
│   ├── cli.py                            # 11 compact JSON subcommands (<450 tokens/call for 27B models)
│   ├── webapp.py                         # Air-gapped mobile-first 3D PWA Studio (`0.0.0.0:8080`, zero CDNs — separate polish track)
│   └── drivers/
│       ├── bambu_lan.py                  # Real Bambu Lab P2S LAN-Only FTPS `:990` (TLS session reuse) + MQTTS `:8883` (`bblp` + Access Code) + `qa_report.md`
│       ├── hardware.py                   # Guarded `--mode hardware` printer driver (mandatory `--confirm`)
│       └── sim.py                        # Bambu P2S digital twin with `--inject-fault thermal-drift|extrusion-stall`
├── tests/                                # 16 unit tests (watertight STL, DFM repair, slicer, voice parser, Bambu faults, safety gate)
├── scripts/{install.sh,smoke_test.sh}    # 1-command install & 10-step zero-hardware smoke test
├── brief/one_page_brief.{md,html}        # Contest 1-page brief (Markdown + print-ready Letter HTML)
└── docs/                                 # Pure-black Obsidian Sphinx Book Theme docs (cyan `#38bdf8`) + auto-generated `taskboard_blueprint.svg`
```

### Compact CLI Contract (`rapidproto`)
Every command MUST emit strict JSON under `450` estimated tokens:
`status` · `generate` · `build` · `dfm-check` · `auto-repair` · `slice` · `dispatch` · `watch` · `converse` · `serve` · `run`.

### Core Parametric Part Specs
- **`datacenter_taskboard` (`180 × 120 × 28 mm`):** 3× MSA SFP cages (`13.9 × 9.2 mm` + `clearance_mm`), 3× keyed SC sockets (`9.4 × 9.4 mm` + keyway notch), 6-slot pickup staging rail, 4 corner optical fiducial pads, M4 clamp tabs (`wall_mm >= 1.6`, `clearance_mm >= 0.20`).
- **`zed_camera_mount` (`84 × 52 × 44 mm`):** Tilted Stereolabs ZED X Nano bracket (`tilt_deg <= 45` to pass overhang DFM) with M3 bosses, gussets, and GMSL2 cable slot.
- **`rebot_gripper_finger` (`68 × 22 × 18 mm`):** Tapered Seeed reBot Arm finger pad with serrated grip teeth and center connector relief groove.

---

## 3. Hardware Integration Details (For Separate On-Machine Sessions)

When connecting physical hardware on **Dell Pro Precision GB10** + **Bambu Lab P2S** + **Workbench Mic/Speaker**:

1. **Bambu Lab P2S Touchscreen Prerequisites:**
   - Enable **Settings → LAN Only → ON** AND **Developer Mode → ON** on the printer touchscreen.
   - Populate `.env` (never committed): `BAMBU_HOST`, `BAMBU_SERIAL`, `BAMBU_ACCESS_CODE`.
2. **Protocol & Safety Invariants (DO NOT RELAX):**
   - Local FTPS (`:990`, implicit TLS with session reuse) uploads `.gcode.3mf`; MQTTS (`:8883`, user `bblp`, pass `BAMBU_ACCESS_CODE`) subscribes to `device/{serial}/report` and publishes to `device/{serial}/request`.
   - Every mutating `--mode hardware` action (`dispatch`, `run`) MUST block (exit code `2`, `"status": "blocked"`) without `--confirm`.
   - Thermal drift (`|nozzle - target| > 12°C` while printing) or extrusion stall triggers autonomous `PAUSE` + writes `outputs/qa_report.md`.
3. **CAD Kernel, Slicer & Voice Upgrades on Dell GB10 (`linux-aarch64`):**
   - Optional `build123d` (`--cad-kernel build123d`) integrates cleanly via `pixi.toml` `hardware` feature (`conda-forge` `ocp` / `build123d` on ARM64).
   - Optional `orca-slicer` / `prusa-slicer` CLI is auto-detected by `slicer.py` before falling back to `builtin-p2s`.
   - Local voice pipeline supports `faster-whisper` (ASR) + `piper` / `kokoro-onnx` (TTS) on the GB10's 128 GB unified memory with zero cloud calls.
4. **Deferred Web / Mobile App Track (`src/rapidprototyper/webapp.py`):**
   - Web/mobile PWA customization and live voice streaming UI refinements will be handled in a dedicated repo session; keep zero external CDNs and strict watertight STL (`open_edges == 0`, `non_manifold_edges == 0`).

---

## 4. Theme, Docs, Verification & Git Rules

1. **Accent Color:** Ice Cyan (`--brand-accent: #38bdf8`) in `docs/source/_static/css/custom.css`.
2. **Sphinx Book Hygiene:** Use `:::{card-footer}`, quote Mermaid edge labels containing `--`, keep `:sync-group: platform` (`linux`/`macos`/`windows`) tabs across all instructions, and enforce zero-warning builds (`-W`).
3. **Git Conventions:** Present-tense verbs (`Add`, `Update`, `Fix`, `Remove`), logical multi-commit history, never commit `.env`/`outputs/`/`.pixi/`/`docs/_build/`, and never push unprompted.
4. **Mandatory Verification Before Every Commit:**

```bash
# 1. 10-step zero-hardware end-to-end smoke test
bash scripts/smoke_test.sh

# 2. Full unit test suite (16 tests)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 3. Strict zero-warning Sphinx HTML build
sphinx-build -b html -E -a -W --keep-going docs docs/_build/html
```
