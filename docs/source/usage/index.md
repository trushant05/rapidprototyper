# Usage & Examples

Complete CLI reference, parametric part catalog, and worked zero-hardware & Bambu Lab P2S LAN workflows for **RapidPrototyper**.

## Compact JSON CLI Reference (`rapidproto`)

Every command returns deterministic, bounded JSON (`< 450` tokens) tailored for local `Qwen 3.8 27B` / `PPLX 27B` agents on Dell Pro Precision GB10:

| Command | Key Flags | Behavior |
| :--- | :--- | :--- |
| `rapidproto status` | `--mode sim\|hardware` | Read-only check of CAD kernels, local slicer, ASR/TTS backends, and Bambu P2S status. |
| `rapidproto generate` | `--part`, `--wall-mm`, `--clearance-mm`, `--sfp-bays`, `--sc-bays`, `--tilt-deg`, `--clamp-tabs`, `--preset nominal\|defect`, `--cad-kernel auto\|builtin\|build123d` | Builds watertight `.stl`, AP214 `.step`, `.obj`, 4-view `.svg`, and runs 5-point DFM check. |
| `rapidproto build <script.py>` | `--params JSON`, `--out-dir` | Executes a user- or LLM-authored parametric Python script (`build(params) -> GridSolid\|Mesh`) and runs DFM. |
| `rapidproto dfm-check <stl>` | `--params JSON`, `--nozzle-mm 0.4` | Parses actual binary/ASCII `.stl` triangles for 5-point FDM manufacturability & `fix_hints`. |
| `rapidproto auto-repair` | `--part`, `--preset defect\|nominal`, `--out-dir` | Runs closed-loop `v1 (DFM FAIL) → v2 (5/5 DFM PASS)` parametric repair. |
| `rapidproto slice <stl>` | `--material PLA\|PETG\|ABS`, `--layer-height`, `--infill`, `--slicer auto\|builtin\|orca\|prusa` | Slices for Bambu Lab P2S into a valid ZIP `.gcode.3mf` + JSON print manifest. |
| `rapidproto dispatch <3mf>` | `--mode sim\|hardware`, `--confirm` | Dispatches `.gcode.3mf` via sim twin or Bambu LAN FTPS `:990` + MQTTS `:8883` (`--confirm` required for hardware). |
| `rapidproto watch` | `--mode sim\|hardware`, `--inject-fault none\|thermal-drift\|extrusion-stall`, `--cycles` | Polls nozzle/bed/layer telemetry, pauses autonomously on faults, and writes `outputs/qa_report.md`. |
| `rapidproto converse "<text>"` | `--part`, `--speak`, `--out-dir` | Parses natural-language CAD/DFM intent, mutates parameters, rebuilds STL, and runs DFM. |
| `rapidproto serve` | `--host 0.0.0.0`, `--port 8080`, `--mode sim\|hardware` | Serves the air-gapped mobile-first 3D PWA Studio over local LAN. |
| `rapidproto run` | `--mode sim\|hardware`, `--confirm`, `--out-dir` | Runs the complete flagship taskboard pipeline (`defect → repair → slice → dispatch`). |

## Built-In Parametric Parts Catalog

| Part ID | Default Envelope | Key Named Parameters | Purpose |
| :--- | :--- | :--- | :--- |
| `datacenter_taskboard` | `180 × 120 × 28 mm` | `wall_mm=2.4`, `clearance_mm=0.30`, `sfp_bays=3`, `sc_bays=3`, `clamp_tabs=4`, `mount_hole_mm=4.4` | Flagship 3×SFP (`13.9×9.2 mm`) + 3×SC (`9.4×9.4 mm` keyed) AI-for-Industry datacenter optics taskboard with 6-slot staging rail & corner fiducials. |
| `zed_camera_mount` | `84 × 52 × 44 mm` | `wall_mm=3.0`, `tilt_deg=20.0`, `mount_hole_mm=3.4`, `clearance_mm=0.30` | Angled Stereolabs ZED X Nano stereo camera mount with M3 bosses, side gussets, and GMSL2/USB cable slot. |
| `rebot_gripper_finger` | `68 × 22 × 18 mm` | `wall_mm=2.6`, `tilt_deg=8.0`, `grip_teeth=7`, `mount_hole_mm=3.3` | Custom tapered parallel-jaw finger pad for Seeed reBot Arm with serrated SFP/SC gripping teeth. |

```{toctree}
:maxdepth: 2

examples
components
```
