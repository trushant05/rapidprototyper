# Installation

## Prerequisites

- **Python:** 3.10+
- **OS:** Linux (Ubuntu 22.04/24.04), macOS, or Windows (PowerShell / WSL2)
- **Optional Hardware:** Replace with GPU / Jetson / robot / printer requirements when running `--mode hardware`.

:::{admonition} Synced Platform Selector
:class: tip

Picking **Linux**, **macOS**, or **Windows** on any tab below persists in your browser and updates every command block across the entire documentation site.
:::

## Local Python Setup

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper
bash scripts/install.sh
source .venv/bin/activate
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper
bash scripts/install.sh
source .venv/bin/activate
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
```
:::

::::

## Documentation Environment (Optional)

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
source .venv/bin/activate
pip install -r docker/requirements.txt
sphinx-build -b html -E -a -W --keep-going docs docs/_build/html

# Live auto-reloading preview at http://localhost:8000
sphinx-autobuild docs docs/_build/html --port 8000
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
source .venv/bin/activate
pip install -r docker/requirements.txt
sphinx-build -b html -E -a -W --keep-going docs docs/_build/html

# Live auto-reloading preview at http://localhost:8000
sphinx-autobuild docs docs/_build/html --port 8000
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
.venv\Scripts\Activate.ps1
pip install -r docker\requirements.txt
sphinx-build -b html -E -a -W --keep-going docs docs\_build\html

# Live auto-reloading preview at http://localhost:8000
sphinx-autobuild docs docs\_build\html --port 8000
```
:::

::::

:::{dropdown} Docker Compose Live Docs Preview
:icon: container

```bash
cd docker
docker compose up --build
```

Open `http://localhost:8000` in your browser for live-reloading documentation without installing Python dependencies on the host.
:::
