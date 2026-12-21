# UI Components

All **Sphinx Book Theme**, **sphinx-design**, and **sphinx-togglebutton** content blocks below are pre-styled for the pure-black Obsidian dark theme (and monochrome light mode) and automatically inherit `--brand-accent` from `docs/source/_static/css/custom.css`.

---

## Admonitions

:::{note}
Highlight architecture context, invariants, or default configuration behavior.
:::

:::{tip}
Share workflow shortcuts, performance wins, or local-inference best practices.
:::

:::{important}
Call out required flags, hardware constraints, or breaking assumptions.
:::

:::{warning}
Warn operators before modifying calibration files, network settings, or hardware limits.
:::

:::{admonition} Safety Gate
:class: danger

Mutating physical hardware commands require explicit `--confirm` authorization.
:::

---

## Synced Platform Tabs

All command blocks across the site share `:sync-group: platform` (`linux`, `macos`, `windows`). Switching your OS once persists in `localStorage` across every page and supports direct links like `?platform=windows`:

::::{tab-set}
:sync-group: platform

:::{tab-item} Linux
:sync: linux

```bash
source .venv/bin/activate
rapidproto status --mode sim
rapidproto run --mode sim
```
:::

:::{tab-item} macOS
:sync: macos

```zsh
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

---

## Collapsible Dropdowns & Toggle Buttons

Use `{dropdown}` (`sphinx-design`), `:class: dropdown` on admonitions, or `{toggle}` (`sphinx-togglebutton`) to keep dense logs, formulas, and optional setup steps tidy.

:::{dropdown} Expandable Configuration & Troubleshooting Details
:icon: gear

Place optional environment flags, advanced CLI overrides, or long JSON payloads inside collapsible cards so primary pages stay scannable on desktop and mobile.
:::

```{admonition} Collapsible Admonition (:class: dropdown)
:class: tip dropdown

Any standard admonition (`note`, `tip`, `warning`) becomes collapsible simply by adding `:class: dropdown`.
```

```{toggle}
This content block is powered by `sphinx-togglebutton` (`{toggle}`), which is handy for hiding reference outputs, proofs, or verbose traces until clicked.
```

---

## Cards, Badges & Buttons

:::::{grid} 1 1 2 2
:gutter: 3

::::{grid-item-card} Obsidian Interactive Card
:class-card: project-card

Combine hover-elevated cards with Linear-style translucent dark badges and clean action buttons.

:::{button-ref} ../getting_started/quickstart
:color: primary

Open Quickstart
:::

:::{card-footer}
{bdg-primary}`Primary` {bdg-success}`Verified` {bdg-info}`Local` {bdg-warning}`Beta` {bdg-danger}`Safety` {bdg-secondary}`v0.1.0`
:::
::::

::::{grid-item-card} Keyboard Shortcuts & Inline Code
:class-card: project-card

Press {kbd}`Ctrl` + {kbd}`K` (or {kbd}`⌘` + {kbd}`K`) anywhere on the site to open instant local search, or inspect `src/rapidprototyper/cli.py`.

:::{card-footer}
{bdg-primary}`Search` {bdg-secondary}`Copybutton`
:::
::::

:::::

---

## Margin Notes & Boxed Sidebars

```{margin} Tufte Margin Note
On wide screens, `{margin}` blocks pop neatly into the right margin so readers get auxiliary context without losing their place in the main prose. On phones and tablets, they stack cleanly inline.
```

Sphinx Book Theme is inspired by Edward Tufte's book typography. Margin notes sit quietly alongside explanatory paragraphs, making them ideal for hardware callouts, latency notes, or paper citations while preserving uninterrupted reading flow.

```{sidebar} Boxed Sidebar Callout
Use `{sidebar}` when tangential material deserves a distinct elevated card with a title (e.g., hardware bill of materials or version compatibility notes).
```

Boxed sidebars float neatly beside technical prose on desktop and collapse cleanly into full-width obsidian cards on mobile screens.

---

## Epigraphs & Blockquotes

```{epigraph}
Make the deterministic simulation path effortless so every reviewer can verify the system in sixty seconds before touching hardware.

-- Engineering Design Principle
```

---

## Full-Width Content

Add `:class: full-width` to wide benchmark tables, containers, or architecture callouts so they expand across the right margin on desktop screens:

```{admonition} Full-Width Benchmark Container
:class: note full-width

Applying `:class: full-width` lets wide comparison matrices, multi-column telemetry tables, or large figures breathe across the full article width on desktop while remaining smoothly scrollable on mobile.
```
