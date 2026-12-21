# Troubleshooting & FAQ

## Hardware Run Returns `"status": "blocked"`

Mutating `--mode hardware` commands intentionally require `--confirm`. Review the dry-run plan first, then append `--confirm`.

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
source .venv/bin/activate
make -C docs clean html
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
source .venv/bin/activate
make -C docs clean html
```
:::

:::{tab-item} Windows
:sync: windows

```powershell
.venv\Scripts\Activate.ps1
docs\make.bat clean
docs\make.bat html
```
:::

::::
