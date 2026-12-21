# Troubleshooting & FAQ

## Hardware Dispatch Returns `"status": "blocked"`

Mutating `--mode hardware` commands (`dispatch` and `run`) intentionally enforce a safety confirmation gate and return exit code `2` unless `--confirm` is explicitly passed. Inspect the 5/5 DFM score and slice manifest first, then pass `--confirm`.

## Bambu Lab P2S Refuses MQTTS `:8883` Commands

- Verify **both** **LAN Only Mode** AND **Developer Mode** are enabled on the Bambu Lab P2S LCD under **Settings → Network**.
- Confirm your workstation and P2S are on the same local subnet and firewalls allow outbound TCP `8883` (MQTTS) and `990` (implicit FTPS) + passive FTPS ports.
- Verify `paho-mqtt` is installed (`pixi install -e hardware` or `pip install -e ".[hardware]"`).

## Mobile Browser Blocks Push-to-Talk Mic Over LAN HTTP

Modern iOS Safari and Android Chrome restrict `SpeechRecognition` / `getUserMedia` on non-HTTPS LAN origins (`http://192.168.x.x:8080`). You have two instant options:

1. Type prompts directly or tap the one-touch quick-command chips in the mobile PWA Studio, OR
2. Run a local self-signed reverse proxy (or access via `http://localhost:8080` on the Dell Pro Precision GB10) to unlock browser microphone capture.

## `dfm-check` Fails With `min_wall_and_tolerance`

The 5-point DFM validator parses actual binary `.stl` triangles and requires wall thickness `>= 1.6 mm` (4 perimeters for a `0.4 mm` nozzle) and mating clearance `>= 0.20 mm` for SFP/SC slip fit. Run `rapidproto auto-repair` (or click **Auto-Repair to 5/5** in the 3D Studio) to resolve all hints automatically.

## Documentation Still Displays Light Mode

`sphinx-book-theme` caches your prior mode toggle in browser `localStorage`. Clear it once in DevTools Console to pick up the default pure-black theme:

```js
localStorage.removeItem("theme");
location.reload();
```

## Rebuilding Docs From Scratch

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
pixi run -e docs docs-build
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
pixi run -e docs docs-build
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
pixi run -e docs docs-build
```
:::

::::
