# Changelog

## v0.1.0 — Dell Pro Precision × NVIDIA × Perplexity Portable Computer Hackathon Release

- Added zero-dependency watertight parametric CAD mesh engine (`cad_engine.py`) with binary STL, ISO-10303-21 AP214 faceted STEP, Wavefront OBJ, 4-view Obsidian SVG blueprint generation, custom script execution (`rapidproto build`), and optional `build123d` kernel support.
- Added three robotics/datacenter parametric generators (`parts.py`): flagship **3×SFP + 3×SC Datacenter Optics Taskboard** (`180 × 120 × 28 mm`), **Stereolabs ZED X Nano Angled Mount**, and **Seeed reBot Arm Textured Gripper Finger**.
- Added 5-point deterministic STL DFM validator and closed-loop `v1 → v2` auto-repair (`dfm.py`).
- Added local Bambu Lab P2S slicer (`slicer.py`) generating valid ZIP `.gcode.3mf` packages and JSON print manifests with OrcaSlicer / PrusaSlicer CLI auto-detection.
- Added Bambu Lab P2S LAN-Only + Developer Mode driver (`bambu_lan.py`, `hardware.py`) over local MQTTS `:8883` + implicit FTPS `:990` and digital-twin fault-watch simulator (`sim.py`) writing `outputs/qa_report.md`.
- Added local conversational voice pipeline (`voice.py`) and zero-CDN mobile-first 3D PWA Studio (`webapp.py`).
- Added self-contained `pixi.toml` (Pixi 0.63), multi-target `docker/Dockerfile` (`runtime` + `docs`), Perplexity Portable Computer `skills/rapidprototyper/SKILL.md`, 16 unit tests, and strict zero-warning Sphinx Book documentation.
