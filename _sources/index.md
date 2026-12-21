# RapidPrototyper

```{raw} html
<div class="portfolio-hero">
  <div class="hero-eyebrow">
    <span class="hero-dot"></span>
    Dell Pro Precision GB10 · Perplexity Portable Computer · v0.1.0 · Apache 2.0
  </div>
  <div class="hero-title">RapidPrototyper</div>
  <p class="hero-subtitle">
    Voice-driven, 100% air-gapped parametric CAD, 5-point STL DFM auto-repair, mobile-first 3D PWA Studio, and LAN-Only Bambu Lab P2S orchestration, running locally at <strong>0 cloud credits</strong>.
  </p>
  <div class="hero-actions">
    <a class="btn-modern-primary" href="source/getting_started/quickstart.html">60-Second Quickstart &rarr;</a>
    <a class="btn-modern-ghost" href="source/overview/architecture.html">Architecture</a>
    <a class="btn-modern-ghost" href="source/usage/examples.html">Worked Examples</a>
    <a class="btn-modern-ghost" href="source/api/index.html">API Reference</a>
  </div>
</div>
```

## Key Capabilities

:::::{grid} 1 1 3 3
:gutter: 3

::::{grid-item-card} Watertight Voice-to-CAD + DFM Repair
:class-card: project-card

Generates real, strictly 2-manifold binary `.stl`, AP214 `.step`, `.obj`, and 4-view `.svg` blueprints in `< 10 ms`, including the flagship **3×SFP + 3×SC Datacenter Optics Taskboard** (`180 × 120 × 28 mm`). Runs a 5-point STL DFM audit and auto-repairs `v1 (4/5 FAIL) → v2 (5/5 PASS)` automatically.

:::{card-footer}
{bdg-primary}`Watertight STL` {bdg-success}`5/5 DFM Auto-Repair`
:::
::::

::::{grid-item-card} Air-Gapped Mobile 3D PWA Studio
:class-card: project-card

Zero-CDN, installable mobile & desktop PWA served over local LAN (`0.0.0.0:8080`). Features an interactive HTML5 Canvas 3D STL viewer, push-to-talk microphone & local TTS replies, real-time parametric sliders, and one-tap DFM repair.

:::{card-footer}
{bdg-primary}`Mobile PWA` {bdg-secondary}`0 External CDNs`
:::
::::

::::{grid-item-card} Bambu Lab P2S LAN-Only + Fault Watch
:class-card: project-card

Dispatches locally sliced `.gcode.3mf` packages via implicit **FTPS `:990`** and monitors live **MQTTS `:8883`** telemetry with zero Bambu Cloud traffic. Enforces mandatory `--confirm` gating and triggers autonomous safe pause + `qa_report.md` on thermal drift or extrusion stall.

:::{card-footer}
{bdg-primary}`MQTTS :8883` {bdg-secondary}`--confirm Gate`
:::
::::

:::::

## Flagship Synergy Artifact: 3×SFP + 3×SC Optics Taskboard

```{image} source/_static/images/taskboard_blueprint.svg
:alt: Auto-generated 4-view orthographic SVG blueprint of the 180x120x28 mm 3xSFP + 3xSC Datacenter Optics Taskboard
:width: 100%
:align: center
```

## 60-Second Quickstart (Pixi or Docker)

Select your operating system once, and every command block across the documentation updates automatically.

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper

# Option A: Self-contained Pixi workspace (recommended on Dell Pro Precision GB10)
pixi run smoke-test
pixi run serve          # Mobile & desktop 3D PWA Studio on http://<lan-ip>:8080

# Option B: Docker Compose (zero host Python install)
cd docker && docker compose up --build app
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper

# Option A: Self-contained Pixi workspace
pixi run smoke-test
pixi run serve          # Mobile & desktop 3D PWA Studio on http://<lan-ip>:8080

# Option B: Pure Python stdlib quick run
bash scripts/smoke_test.sh
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper

# Option A: Pixi workspace
pixi run demo-taskboard
pixi run serve          # Mobile & desktop 3D PWA Studio on http://localhost:8080

# Option B: Local Python virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
rapidproto run --mode sim
```
:::

::::

## End-to-End Local System Pipeline

```{mermaid}
flowchart TD
    VOICE[Local Mic / Phone PWA<br/>faster-whisper + Web Speech] --> LLM[Perplexity Portable Computer<br/>Qwen 3.8 27B on GB10]
    LLM -->|"compact JSON CLI"| CAD[Parametric CAD Engine<br/>Watertight STL / STEP / SVG]
    CAD --> DFM[5-Point STL DFM Check]
    DFM -->|"v1 FAIL -> fix_hints"| CAD
    DFM -->|"5/5 PASS"| SLICE[Local Bambu P2S Slicer<br/>.gcode.3mf + Manifest]
    SLICE -->|"--confirm Safety Gate"| LAN[Bambu Lab P2S<br/>FTPS :990 + MQTTS :8883]
    LAN -->|"Thermal / Stall Fault"| PAUSE[Autonomous Safe Pause<br/>+ outputs/qa_report.md]
```

```{toctree}
:maxdepth: 2
:caption: Overview
:hidden:

source/overview/index
source/overview/architecture
source/overview/implementation
source/overview/changelog
```

```{toctree}
:maxdepth: 2
:caption: Getting Started
:hidden:

source/getting_started/index
```

```{toctree}
:maxdepth: 2
:caption: Usage & Examples
:hidden:

source/usage/index
```

```{toctree}
:maxdepth: 2
:caption: API & References
:hidden:

source/api/index
source/references/index
```
