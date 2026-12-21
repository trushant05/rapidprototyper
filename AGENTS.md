# AGENTS.md — RapidPrototyper Developer & Agent Guide

**RapidPrototyper** is an air-gapped, voice-driven parametric CAD, 5-point STL DFM auto-repair, mobile 3D PWA Studio, and LAN-Only Bambu Lab P2S orchestration stack targeting **Dell Pro Precision GB10 (128 GB Unified Memory)** with **Perplexity Portable Computer (`Qwen 3.8 27B` / `PPLX 27B`)**.

---

## 1. Repository Map

- `src/rapidprototyper/cad_engine.py` — Watertight `GridSolid` CSG, binary/ASCII STL, AP214 STEP, Wavefront OBJ, 4-view Obsidian SVG blueprint, and custom script executor (`rapidproto build`).
- `src/rapidprototyper/parts.py` — Parametric generators (`datacenter_taskboard`, `zed_camera_mount`, `rebot_gripper_finger`) and optional `build123d` bridge.
- `src/rapidprototyper/dfm.py` — Direct STL 5-point FDM DFM validator and closed-loop `v1 → v2` auto-repair.
- `src/rapidprototyper/slicer.py` — Local OrcaSlicer/PrusaSlicer wrapper + deterministic Bambu Lab P2S `.gcode.3mf` slicer.
- `src/rapidprototyper/voice.py` — Offline `faster-whisper` ASR, local TTS (`piper`/`kokoro-onnx`/`say`/`espeak-ng`), and deterministic intent parser.
- `src/rapidprototyper/webapp.py` — Air-gapped mobile-first 3D PWA Studio (`0.0.0.0:8080`, zero external CDNs).
- `src/rapidprototyper/drivers/{bambu_lan,hardware,sim}.py` — Bambu Lab P2S LAN-Only FTPS `:990` + MQTTS `:8883` transport and fault-watch digital twin.
- `src/rapidprototyper/core.py` & `cli.py` — Orchestrator and compact `< 450`-token JSON CLI (`rapidproto`).
- `skills/rapidprototyper/SKILL.md` — Perplexity Portable Computer agent skill.
- `pixi.toml` & `docker/{Dockerfile,docker-compose.yml}` — Self-contained Pixi 0.63 and multi-target container definitions.
- `brief/one_page_brief.{md,html}` — Executive 1-page hackathon brief (Markdown + print-ready HTML).
- `docs/` — Pure-black Obsidian Sphinx Book Theme documentation with synced platform tabs and `autodoc`.

---

## 2. Engineering & Safety Rules

1. **Zero Cloud Execution:** Never add external CDN links to `webapp.py`, never call cloud voice/CAD/printer APIs, and keep `cloud_credits_used == 0`.
2. **Mandatory Hardware Safety Gate:** Every mutating `--mode hardware` action (`dispatch`, `run`) MUST require explicit `--confirm` and read credentials strictly from `.env` / environment variables (`BAMBU_HOST`, `BAMBU_SERIAL`, `BAMBU_ACCESS_CODE`).
3. **Strict Watertight Geometry:** Every built-in part must maintain `open_edges == 0`, `non_manifold_edges == 0`, and positive signed volume.
4. **Compact JSON Output:** Keep CLI responses bounded under `450` tokens for reliable 27B local tool calling.
5. **Sphinx Dark Theme Hygiene:** Never use legacy `+++`/`^^^` card separators, always quote Mermaid edge labels containing `--`, keep `:sync-group: platform` tabs synced, and enforce zero-warning builds (`-W`).

---

## 3. Mandatory Verification Commands

```bash
# 1. 10-step zero-hardware end-to-end smoke test
bash scripts/smoke_test.sh

# 2. Full unit test suite (16 tests)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# 3. Strict zero-warning Sphinx HTML build
pixi run -e docs docs-build
```
