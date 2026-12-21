# Quickstart

## 1. Zero-Hardware Verification (`--mode sim`)

Run the full workflow deterministically without connecting any external hardware:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
bash scripts/smoke_test.sh

# Or invoke the CLI directly
source .venv/bin/activate
rapidproto status --mode sim
rapidproto run --mode sim
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
bash scripts/smoke_test.sh

# Or invoke the CLI directly
source .venv/bin/activate
rapidproto status --mode sim
rapidproto run --mode sim
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
.venv\Scripts\Activate.ps1
rapidproto status --mode sim
rapidproto run --mode sim
```
:::

::::

## 2. Connecting Physical Hardware (`--mode hardware`)

Copy `.env.example` to `.env`, populate your local device endpoints/secrets, verify read-only status, and run with `--confirm`:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
cp .env.example .env
# Edit .env with your hardware host/credentials
rapidproto status --mode hardware
rapidproto run --mode hardware --confirm
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
cp .env.example .env
# Edit .env with your hardware host/credentials
rapidproto status --mode hardware
rapidproto run --mode hardware --confirm
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
Copy-Item .env.example .env
# Edit .env with your hardware host/credentials
rapidproto status --mode hardware
rapidproto run --mode hardware --confirm
```
:::

::::

## 3. Running With an AI Agent Harness (Optional)

Load `skills/rapidprototyper/SKILL.md` into your local agent harness (such as Perplexity Portable Computer) so the model invokes `rapidproto` with strict JSON responses and hardware safety gating.
