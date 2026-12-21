# Architecture

## System Dataflow

```{mermaid}
flowchart TD
    USER[Engineer / Phone PWA / Local Mic] --> VOICE[voice.py<br/>faster-whisper + Intent Parser + Local TTS]
    USER --> PWA[webapp.py<br/>Air-Gapped 3D Canvas PWA :8080]
    VOICE --> SKILL[skills/rapidprototyper/SKILL.md<br/>Perplexity Portable Computer 27B]
    SKILL -->|"compact <450-token JSON"| CLI[cli.py<br/>rapidproto Entrypoint]
    PWA --> CORE[core.py<br/>Workflow & Safety Gate]
    CLI --> CORE
    CORE --> CAD[cad_engine.py + parts.py<br/>Watertight STL / STEP / OBJ / SVG]
    CAD --> DFM[dfm.py<br/>5-Point STL Audit & Auto-Repair]
    DFM -->|"fix_hints loop"| CAD
    DFM -->|"5/5 PASS"| SLICE[slicer.py<br/>Orca / Prusa / Builtin P2S .gcode.3mf]
    SLICE -->|"--mode sim"| SIM[drivers/sim.py<br/>Bambu P2S Digital Twin + Fault Injection]
    SLICE -->|"--mode hardware --confirm"| HW[drivers/hardware.py + bambu_lan.py<br/>LAN FTPS :990 + MQTTS :8883]
    SIM --> QA[outputs/qa_report.md<br/>Autonomous Safe Pause Report]
    HW --> QA
```

## Module Responsibilities

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **Watertight CAD Engine** | `src/rapidprototyper/cad_engine.py` | Coordinate-partitioned CSG (`GridSolid`), pinch-edge repair, binary/ASCII STL parser & writer, AP214 faceted STEP, Wavefront OBJ, 4-view Obsidian SVG blueprints, and custom script runner (`rapidproto build`). |
| **Parametric Parts Catalog** | `src/rapidprototyper/parts.py` | Named-parameter generators for `datacenter_taskboard` (`180×120×28 mm` 3×SFP + 3×SC), `zed_camera_mount`, and `rebot_gripper_finger`, plus optional `build123d` kernel bridge. |
| **5-Point DFM & Auto-Repair** | `src/rapidprototyper/dfm.py` | Direct STL triangle audit (manifoldness, P2S `256³ mm` volume, ray-slab wall thickness + clearance, `> 45°` overhangs, PEI bed contact) and deterministic closed-loop `v1 → v2` auto-repair. |
| **Local Slicer** | `src/rapidprototyper/slicer.py` | Invokes local `orca-slicer` / `prusa-slicer` CLI when present or falls back to deterministic Bambu Lab P2S CoreXY slicing producing a valid ZIP `.gcode.3mf` + JSON manifest. |
| **Bambu LAN Transport** | `src/rapidprototyper/drivers/bambu_lan.py` | Air-gapped LAN-Only + Developer Mode client: implicit FTPS `:990` upload with TLS session reuse, MQTTS `:8883` (`bblp` + `BAMBU_ACCESS_CODE`), shared thermal/extrusion fault evaluator, and `qa_report.md` generator. |
| **Hardware & Sim Drivers** | `src/rapidprototyper/drivers/{hardware,sim}.py` | Clean `--mode hardware` (`--confirm` mandatory) and `--mode sim` digital-twin drivers with `--inject-fault thermal-drift\|extrusion-stall`. |
| **Local Voice Pipeline** | `src/rapidprototyper/voice.py` | Pluggable local ASR (`faster-whisper`), local TTS (`piper` / `kokoro-onnx` / `say` / `espeak-ng`), and deterministic natural-language engineering intent parser. |
| **Mobile-First 3D PWA** | `src/rapidprototyper/webapp.py` | Python stdlib `ThreadingHTTPServer` (`0.0.0.0:8080`, zero external CDNs) serving an installable PWA with pure-JS HTML5 Canvas 3D shaded/wireframe STL viewer, push-to-talk voice, sliders, DFM repair, and guarded Bambu P2S control. |
| **Compact JSON CLI** | `src/rapidprototyper/cli.py` | `rapidproto` entrypoint emitting bounded `< 450`-token JSON tuned for local `Qwen 3.8 27B` / `PPLX 27B` tool calls. |
| **Agent Skill** | `skills/rapidprototyper/SKILL.md` | Perplexity Portable Computer skill playbook enforcing DFM-first verification and `--confirm` safety gating. |

## Watertight Mesh Guarantee

Unlike naive primitive-concatenation STL generators that suffer from overlapping faces and T-junctions, `GridSolid` collects every unique boundary coordinate plane across all boolean unions (`add_box`) and subtractions (`cut_box`, `cut_hole_z`, `cut_hole_y`), evaluates exact cell occupancy, automatically eliminates any diagonal checkerboard pinch edges, and emits outward counter-clockwise quads with shared vertices. Smooth orientation-preserving vertex transforms (`det(J) > 0`) add angled tilts (`zed_camera_mount`) and ergonomic tapers (`rebot_gripper_finger`) without altering edge topology — guaranteeing `open_edges == 0` and `non_manifold_edges == 0` across every generated STL.
