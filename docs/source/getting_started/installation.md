# Installation

## Prerequisites

- **Runtime:** [Pixi](https://pixi.sh/) `0.63+` (recommended for 1-command cross-platform reproducibility), Docker Engine + Compose, or Python `3.10+`.
- **Target Workstation:** Dell Pro Precision GB10 (128 GB Unified Memory) running Perplexity Portable Computer (`Qwen 3.8 27B` / `PPLX 27B`) — or any Linux, macOS, or Windows host for zero-hardware `--mode sim`.
- **Optional Physical Hardware:** Bambu Lab P2S on the same local LAN with **LAN-Only Mode** and **Developer Mode** enabled.

:::{admonition} Synced Platform Selector
:class: tip

Picking **Linux**, **macOS**, or **Windows** on any tab below persists in your browser and updates every command block across the entire documentation site.
:::

## Option A: Self-Contained Pixi Workspace (Recommended)

`pixi.toml` targets `linux-64`, `linux-aarch64` (Dell Pro Precision GB10), `osx-arm64`, and `win-64` with three clean environments: `default` (zero-dependency core + PWA), `hardware` (`paho-mqtt` + `faster-whisper`), and `docs` (Sphinx Book Theme).

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper

# Core CAD, DFM, slicer, sim, and 3D PWA Studio
pixi install
pixi run smoke-test

# Optional: add Bambu LAN MQTTS + local faster-whisper ASR
pixi install -e hardware
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper

# Core CAD, DFM, slicer, sim, and 3D PWA Studio
pixi install
pixi run smoke-test

# Optional: add Bambu LAN MQTTS + local faster-whisper ASR
pixi install -e hardware
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper

# Core CAD, DFM, slicer, sim, and 3D PWA Studio
pixi install
pixi run test
pixi run demo-taskboard

# Optional: add Bambu LAN MQTTS + local faster-whisper ASR
pixi install -e hardware
```
:::

::::

## Option B: Multi-Target Docker Compose

The bundled `docker/Dockerfile` uses `ghcr.io/prefix-dev/pixi:latest` with dedicated `runtime` (`:8080` PWA Studio) and `docs` (`:8000` live Sphinx preview) targets.

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
cd docker
docker compose up --build app     # Air-gapped 3D PWA Studio at http://localhost:8080
# Or run live Sphinx docs at http://localhost:8000:
docker compose up --build docs
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
cd docker
docker compose up --build app     # Air-gapped 3D PWA Studio at http://localhost:8080
# Or run live Sphinx docs at http://localhost:8000:
docker compose up --build docs
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
cd docker
docker compose up --build app     # Air-gapped 3D PWA Studio at http://localhost:8080
# Or run live Sphinx docs at http://localhost:8000:
docker compose up --build docs
```
:::

::::

## Option C: Standard Python Virtual Environment

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
USE_VENV=1 bash scripts/install.sh
source .venv/bin/activate
# Optional hardware extras:
pip install -e ".[hardware]"
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
USE_VENV=1 bash scripts/install.sh
source .venv/bin/activate
# Optional hardware extras:
pip install -e ".[hardware]"
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e .
# Optional hardware extras:
pip install -e ".[hardware]"
```
:::

::::

## Building Documentation Locally

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run -e docs docs-build
# Live preview at http://localhost:8000:
pixi run -e docs docs-serve
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run -e docs docs-build
# Live preview at http://localhost:8000:
pixi run -e docs docs-serve
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run -e docs docs-build
# Live preview at http://localhost:8000:
pixi run -e docs docs-serve
```
:::

::::
