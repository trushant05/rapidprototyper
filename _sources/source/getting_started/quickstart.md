# Quickstart

## 1. Zero-Hardware End-to-End Verification (`--mode sim`)

Verify watertight STL generation, intentional `v1` DFM failure detection, closed-loop `v2` auto-repair, local Bambu P2S slicing, `--confirm` hardware safety gating, thermal-drift autonomous pause, and voice intent parsing in under 3 seconds:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
bash scripts/smoke_test.sh

# Or step through individual commands via Pixi:
pixi run rapidproto auto-repair --part datacenter_taskboard --preset defect --out-dir outputs
pixi run rapidproto slice outputs/datacenter_taskboard_v2_repaired.stl --out-dir outputs
pixi run rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode sim --out-dir outputs
pixi run rapidproto watch --mode sim --inject-fault thermal-drift --out-dir outputs
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
bash scripts/smoke_test.sh

# Or step through individual commands via Pixi:
pixi run rapidproto auto-repair --part datacenter_taskboard --preset defect --out-dir outputs
pixi run rapidproto slice outputs/datacenter_taskboard_v2_repaired.stl --out-dir outputs
pixi run rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode sim --out-dir outputs
pixi run rapidproto watch --mode sim --inject-fault thermal-drift --out-dir outputs
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run demo-taskboard
pixi run rapidproto watch --mode sim --inject-fault thermal-drift --out-dir outputs
pixi run rapidproto converse "Make the SFP clearance 0.35 mm and add 4 M4 clamp tabs" --out-dir outputs
```
:::

::::

## 2. Launch the Air-Gapped Mobile & Desktop 3D PWA Studio

Start the local stdlib server on `0.0.0.0:8080` and open the printed LAN URL from any phone, tablet, or workstation on the same Wi-Fi/Ethernet network (tap **Share → Add to Home Screen** on iOS/Android to install as a standalone PWA):

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run serve
# Opens http://localhost:8080 and http://<lan-ip>:8080 (0 external CDNs)
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run serve
# Opens http://localhost:8080 and http://<lan-ip>:8080 (0 external CDNs)
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run serve
# Opens http://localhost:8080 and http://<lan-ip>:8080 (0 external CDNs)
```
:::

::::

## 3. Bambu Lab P2S LAN-Only + Developer Mode Setup (`--mode hardware`)

RapidPrototyper never uses Bambu Cloud. Enable local LAN control directly on your Bambu Lab P2S touchscreen:

1. On the Bambu Lab P2S LCD, open **Settings → Network → LAN Only Mode** and toggle it **ON**.
2. Enable **Developer Mode** inside the same LAN menu so local MQTTS `:8883` print/pause commands are accepted without cloud authorization.
3. Note the printer's local **IP Address**, **Serial Number** (**Settings → Device**), and 8-character **Access Code**.
4. Copy `.env.example` to `.env` (git-ignored) and fill in `BAMBU_HOST`, `BAMBU_SERIAL`, and `BAMBU_ACCESS_CODE`.

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
cp .env.example .env
# Edit .env with BAMBU_HOST, BAMBU_SERIAL, BAMBU_ACCESS_CODE

pixi run -e hardware rapidproto status --mode hardware
# Review DFM 5/5 + slice manifest first, then confirm explicitly:
pixi run -e hardware rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode hardware --confirm
pixi run -e hardware rapidproto watch --mode hardware --cycles 5
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
cp .env.example .env
# Edit .env with BAMBU_HOST, BAMBU_SERIAL, BAMBU_ACCESS_CODE

pixi run -e hardware rapidproto status --mode hardware
pixi run -e hardware rapidproto dispatch outputs/datacenter_taskboard_v2_repaired.gcode.3mf --mode hardware --confirm
pixi run -e hardware rapidproto watch --mode hardware --cycles 5
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
Copy-Item .env.example .env
# Edit .env with BAMBU_HOST, BAMBU_SERIAL, BAMBU_ACCESS_CODE

pixi run -e hardware rapidproto status --mode hardware
pixi run -e hardware rapidproto dispatch outputs\datacenter_taskboard_v2_repaired.gcode.3mf --mode hardware --confirm
pixi run -e hardware rapidproto watch --mode hardware --cycles 5
```
:::

::::

## 4. Perplexity Portable Computer Local Skill Integration

Point **Perplexity Portable Computer** (`Qwen 3.8 27B` / `PPLX 27B` on Dell Pro Precision GB10) to `skills/rapidprototyper/SKILL.md`. Every `rapidproto` command returns `< 450`-token JSON with explicit `fix_hints`, slice metrics, and mandatory `--confirm` protection.
