# RapidPrototyper

```{raw} html
<div class="portfolio-hero">
  <div class="hero-eyebrow">
    <span class="hero-dot"></span>
    Standalone Project · v0.1.0 · Apache 2.0
  </div>
  <div class="hero-title">RapidPrototyper</div>
  <p class="hero-subtitle">
    Voice-driven, air-gapped parametric CAD, DFM auto-repair, mobile 3D studio, and LAN Bambu Lab P2S orchestration on Dell Pro Precision GB10.
  </p>
  <div class="hero-actions">
    <a class="btn-modern-primary" href="source/getting_started/quickstart.html">Quickstart &rarr;</a>
    <a class="btn-modern-ghost" href="source/overview/architecture.html">Architecture</a>
    <a class="btn-modern-ghost" href="source/api/index.html">API Reference</a>
  </div>
</div>
```

## Key Capabilities

:::::{grid} 1 1 3 3
:gutter: 3

::::{grid-item-card} Core Capability 01
:class-card: project-card

Replace with the primary technical capability, algorithm, or workflow that makes **RapidPrototyper** unique.

:::{card-footer}
{bdg-primary}`Core` {bdg-success}`Local-First`
:::
::::

::::{grid-item-card} Zero-Hardware Verification
:class-card: project-card

Ships with a deterministic `--mode sim` backend so reviewers and CI can verify the full pipeline without physical hardware.

:::{card-footer}
{bdg-primary}`Reproducible` {bdg-secondary}`--mode sim`
:::
::::

::::{grid-item-card} Guarded Hardware Execution
:class-card: project-card

Clean driver boundary (`--mode hardware`) with explicit `--confirm` safety gating and compact JSON CLI output.

:::{card-footer}
{bdg-primary}`Hardware Ready` {bdg-secondary}`Safety Gate`
:::
::::

:::::

## 60-Second Quickstart

Select your operating system once—every command block across the documentation updates automatically.

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper
bash scripts/install.sh
bash scripts/smoke_test.sh
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper
bash scripts/install.sh
bash scripts/smoke_test.sh
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
rapidproto status --mode sim
rapidproto run --mode sim
```
:::

::::

## System Overview

```{mermaid}
flowchart LR
    IN[User / Agent Prompt] --> CLI[rapidproto<br/>Compact JSON CLI]
    CLI --> CORE[rapidprototyper.core<br/>Workflow + Safety Gate]
    CORE --> SIM[drivers.sim<br/>Zero-Hardware Mode]
    CORE --> HW[drivers.hardware<br/>Physical Hardware Mode]
    SIM --> OUT[Structured JSON & Reports]
    HW --> OUT
```

```{toctree}
:maxdepth: 2
:caption: Overview
:hidden:

source/overview/index
source/overview/architecture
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
