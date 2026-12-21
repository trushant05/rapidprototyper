# Examples

## Example 1: Zero-Hardware Simulation Run

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
source .venv/bin/activate
project-cli run --mode sim
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
source .venv/bin/activate
project-cli run --mode sim
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
.venv\Scripts\Activate.ps1
project-cli run --mode sim
```
:::

::::

Expected JSON output:

```json
{
  "project": "project-slug",
  "command": "run",
  "mode": "sim",
  "status": "ok",
  "summary": "Completed placeholder workflow in --mode sim.",
  "metrics": {
    "backend": "sim",
    "elapsed_ms": 12,
    "cloud_credits_used": 0
  }
}
```

## Example 2: Guarded Hardware Run

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
source .venv/bin/activate
project-cli status --mode hardware
project-cli run --mode hardware --confirm
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
source .venv/bin/activate
project-cli status --mode hardware
project-cli run --mode hardware --confirm
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
.venv\Scripts\Activate.ps1
project-cli status --mode hardware
project-cli run --mode hardware --confirm
```
:::

::::

Replace this section with real captured telemetry, photos, or benchmark plots from your hardware setup inside `docs/source/_static/images/`.
