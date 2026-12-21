# RapidPrototyper

> Voice-driven, 100% air-gapped parametric CAD, 5-point STL DFM auto-repair, mobile-first 3D PWA Studio, and LAN-Only Bambu Lab P2S orchestration on **Dell Pro Precision GB10** (**0 cloud credits**).

[![Docs](https://img.shields.io/badge/docs-Sphinx%20Book%20Dark-38bdf8?style=flat-square)](https://trushant05.github.io/rapidprototyper/)
[![Pixi](https://img.shields.io/badge/pixi-0.63%2B-38bdf8?style=flat-square)](pixi.toml)
[![Cloud Credits](https://img.shields.io/badge/cloud%20credits-0-22c55e?style=flat-square)](brief/one_page_brief.md)
[![License](https://img.shields.io/badge/license-Apache%202.0-76b900?style=flat-square)](LICENSE)

Entry #2 for the **Dell Pro Precision × NVIDIA × Perplexity Portable Computer Hackathon**.

---

## What It Builds & Solves

**RapidPrototyper** lets a robotics or hardware engineer speak or type a mechanical design change on a **Dell Pro Precision GB10 (128 GB Unified Memory)** running **Perplexity Portable Computer (`Qwen 3.8 27B` / `PPLX 27B`)**, automatically generate a strictly watertight binary `.stl` + `.step` + `.obj` + 4-view `.svg` blueprint in `< 10 ms`, validate and auto-repair FDM manufacturability defects (`v1 FAIL → v2 5/5 PASS`), slice locally for a **Bambu Lab P2S**, and dispatch over **LAN-Only FTPS `:990` + MQTTS `:8883`** behind a mandatory `--confirm` safety gate — with **0 cloud credits, 0 Bambu Cloud traffic, and 0 external web CDNs**.

### Flagship Synergy Artifact: 3×SFP + 3×SC Datacenter Optics Taskboard

- **Envelope:** `180.0 × 120.0 × 28.0 mm` (watertight `12,340` triangles, `274.64 cm³`, generated in `7.8 ms`).
- **Features:** 3 SFP transceiver cages (`13.9 × 9.2 mm` + parametric `clearance_mm`), 3 SC keyed bulkhead ports (`9.4 × 9.4 mm` + top key slot), 6-slot robot pickup staging rail, 4 corner optical fiducial pads, and 4 M4 workbench clamp tabs.
- **Additional Built-In Parts:** `zed_camera_mount` (angled Stereolabs ZED X Nano bracket with M3 bosses & cable slot) and `rebot_gripper_finger` (textured Seeed reBot Arm finger pad), plus custom Python scripts via `rapidproto build <script.py>`.

---

## 60-Second Quickstart (Pixi, Python, or Docker)

### Option A: Self-Contained Pixi Workspace (Recommended)

```bash
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper

# Full zero-hardware verification (v1 defect -> DFM fail -> v2 5/5 repair -> slice -> safety gate -> thermal-drift auto-pause)
pixi run smoke-test

# Run unit tests (16 tests)
pixi run test

# Launch the air-gapped Mobile & Desktop 3D PWA Studio on http://<lan-ip>:8080
pixi run serve
```

### Option B: Zero-Dependency Python Quick Run

```bash
bash scripts/smoke_test.sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 -m rapidprototyper.cli serve --host 0.0.0.0 --port 8080
```

### Option C: Multi-Target Docker Compose

```bash
cd docker
docker compose up --build app   # Air-gapped 3D PWA Studio on :8080 (mounts ../outputs)
docker compose up --build docs  # Live Sphinx Book docs on :8000
```

---

## Mobile-First Air-Gapped 3D PWA Studio (`:8080`)

Run `pixi run serve` and open `http://<gb10-lan-ip>:8080` from any phone, tablet, or laptop on your local Wi-Fi (tap **Add to Home Screen** on iOS/Android to install as a standalone PWA):

- **Zero External CDNs:** Pure HTML5 Canvas 3D shaded + feature-wireframe STL viewer (drag to orbit, pinch/wheel to zoom, live reload on edit, 2D SVG blueprint tab).
- **Push-to-Talk Voice & Text Chat:** Speaks/parses edits like *"Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs"* with local TTS replies.
- **Live Parametric Sliders & 5-Point DFM Scorecard:** Inject a `v1` thin-wall/tight-clearance defect in 1 click and watch **Auto-Repair to 5/5** heal the geometry live.
- **Safety-Gated Bambu Lab P2S Dispatch + Fault Watch:** Confirm checkbox unlocks print dispatch; simulate `thermal-drift` or `extrusion-stall` to trigger autonomous safe pause and inspect `outputs/qa_report.md`.

---

## Bambu Lab P2S LAN-Only + Developer Mode Setup

1. On the Bambu Lab P2S touchscreen: **Settings → Network → Enable LAN Only Mode** and **Enable Developer Mode**.
2. Copy `.env.example` to `.env` (git-ignored) and set `BAMBU_HOST`, `BAMBU_SERIAL`, and `BAMBU_ACCESS_CODE`.
3. Install hardware extras (`pixi install -e hardware` for `paho-mqtt` + `faster-whisper`) and run:

```bash
pixi run -e hardware rapidproto status --mode hardware
pixi run -e hardware rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode hardware --confirm
pixi run -e hardware rapidproto watch --mode hardware --cycles 5
```

---

## Measured Benchmarks (`--mode sim`)

| Stage / Check | Measured Result |
| :--- | :--- |
| **3×SFP + 3×SC Taskboard Generation (`builtin`)** | **7.8 ms**, `12,340` tris, `watertight=True` (`0` open / `0` non-manifold edges), `180.0 × 120.0 × 28.0 mm` |
| **Closed-Loop DFM Auto-Repair (`v1 → v2`)** | **209.5 ms** — catches `0.90 mm` STL wall + `0.05 mm` clearance (`4/5 FAIL → 5/5 PASS`) |
| **ZED X Nano Overhang Audit (`56° → 25°`)** | **50.5 ms** — catches `26.69%` sloped overhang on STL normals (`3/5 FAIL → 5/5 PASS`) |
| **Local Bambu P2S Slicing (`0.20 mm` PLA)** | **140 layers**, **117.38 g** (`39.36 m`), **164.9 min**, valid ZIP `.gcode.3mf` |
| **CLI JSON Token Budget (`Qwen 3.8 27B`)** | **131 – 354 tokens** per command (`< 450` target) |
| **Cloud Credits / External APIs** | **0** |

---

## Repository Structure

```text
.
├── pixi.toml                             # Pixi 0.63 workspace (default, hardware, docs environments)
├── pyproject.toml                        # Package metadata & `rapidproto` CLI entrypoint
├── .env.example                          # Bambu Lab P2S LAN-Only credential template
├── docker/                               # Multi-target Pixi Dockerfile (runtime + docs) & docker-compose.yml
├── brief/
│   ├── one_page_brief.md                 # Concise 1-page hackathon executive brief
│   └── one_page_brief.html               # Print-ready 1-page PDF/HTML brief
├── skills/rapidprototyper/SKILL.md       # Perplexity Portable Computer 27B agent skill
├── scripts/
│   ├── install.sh                        # Pixi-first (venv fallback) installer
│   └── smoke_test.sh                     # 10-step zero-hardware end-to-end verification
├── src/rapidprototyper/
│   ├── cad_engine.py                     # Watertight GridSolid CSG, binary STL, AP214 STEP, OBJ, 4-view SVG
│   ├── parts.py                          # datacenter_taskboard, zed_camera_mount, rebot_gripper_finger + build123d
│   ├── dfm.py                            # 5-point STL DFM validator + closed-loop v1->v2 auto-repair
│   ├── slicer.py                         # OrcaSlicer/PrusaSlicer CLI + deterministic Bambu P2S .gcode.3mf slicer
│   ├── voice.py                          # Local faster-whisper ASR, local TTS, deterministic CAD intent parser
│   ├── webapp.py                         # Air-gapped mobile-first 3D PWA Studio (:8080, 0 CDNs)
│   ├── core.py                           # Orchestrator & safety gate
│   ├── cli.py                            # Compact <450-token JSON CLI (`rapidproto`)
│   └── drivers/
│       ├── bambu_lan.py                  # Bambu Lab P2S LAN MQTTS :8883 + implicit FTPS :990 + QA reporter
│       ├── hardware.py                   # Guarded physical Bambu P2S driver (--confirm required)
│       └── sim.py                        # Stateful Bambu P2S digital twin + fault injection
├── tests/                                # 16 unittest verification tests
└── docs/                                 # Pure-black Obsidian Sphinx Book Theme documentation
```

---

## License & Citation

Released under the [Apache License 2.0](LICENSE). See [docs](https://trushant05.github.io/rapidprototyper/) and [brief/one_page_brief.md](brief/one_page_brief.md).
