# RapidPrototyper

> Voice-driven, air-gapped parametric CAD, DFM auto-repair, mobile 3D studio, and LAN Bambu Lab P2S orchestration on Dell Pro Precision GB10.

[![Docs](https://img.shields.io/badge/docs-Sphinx%20Book%20Dark-38bdf8?style=flat-square)](https://trushant05.github.io/rapidprototyper/)
[![Python](https://img.shields.io/badge/python-3.10%2B-e4e4e7?style=flat-square)](pyproject.toml)
[![License](https://img.shields.io/badge/license-Apache%202.0-76b900?style=flat-square)](LICENSE)

---

## Table of Contents

1. [Start a New Project From This Template](#start-a-new-project-from-this-template)
2. [Quick Test Without Hardware (60 Seconds)](#quick-test-without-hardware-60-seconds)
3. [Pure-Black UI Theme & Built-In Components](#pure-black-ui-theme--built-in-components)
4. [Local Documentation Preview & GitHub Pages](#local-documentation-preview--github-pages)
5. [AI Agent Onboarding](#ai-agent-onboarding)
6. [Repository Structure](#repository-structure)
7. [License & Citation](#license--citation)

---

## Start a New Project From This Template

This repository is configured to be used as a **standalone GitHub Template** (one dedicated repository per project):

1. Click **Use this template → Create a new repository** on GitHub.
2. Clone your new repository and run the 1-command hydrator to rename placeholders (`RapidPrototyper`, `rapidprototyper`, `rapidprototyper`, `rapidproto`, `skills/rapidprototyper`) and sync the accent theme across code, docs, Mermaid diagrams, and the SVG logo:

```bash
python3 scripts/init_project.py \
  --name "My RapidPrototyper" \
  --slug "my-project-name" \
  --pkg "my_project_name" \
  --cli "my-rapidproto" \
  --tagline "Concise one-sentence description of what this project builds and solves." \
  --github-user "trushant05" \
  --accent cyan
```

### Hydrator Options

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--name` | *(required)* | Display title in docs, hero banner, README, and brief. |
| `--slug` | Derived from `--name` | GitHub repo slug & pip distribution name. |
| `--pkg` | Snake-case `--slug` | Importable Python package directory under `src/`. |
| `--cli` | `<slug>-cli` | Console entrypoint declared in `pyproject.toml`. |
| `--tagline` | Template placeholder | One-sentence summary across README, docs, and `SKILL.md`. |
| `--github-user` | `trushant05` | GitHub owner username for repo/docs links. |
| `--accent` | `cyan` | Dark-theme accent preset: `cyan`, `nvidia`, `silver`, or `violet`. |
| `--dry-run` | `false` | Preview all file updates and renames without writing changes. |

---

## Quick Test Without Hardware (60 Seconds)

Every project built from this template defaults to a deterministic **zero-hardware simulation path (`--mode sim`)** alongside a guarded **`--mode hardware --confirm`** driver boundary:

```bash
git clone https://github.com/trushant05/rapidprototyper.git
cd rapidprototyper
bash scripts/install.sh
bash scripts/smoke_test.sh
```

To connect real hardware, copy `.env.example` to `.env`, set your device endpoints/secrets (never commit `.env`), and run:

```bash
rapidproto status --mode hardware
rapidproto run --mode hardware --confirm
```

---

## Pure-Black UI Theme & Built-In Components

The bundled Sphinx Book Theme site is customized in [docs/source/_static/css/custom.css](docs/source/_static/css/custom.css) and [docs/source/_static/js/responsive-nav.js](docs/source/_static/js/responsive-nav.js) for modern engineering documentation across desktop, tablet, and mobile screens:

- **Obsidian Pure-Black Dark Mode (Default):** `#050505` canvas, `#0B0B0E` elevated surfaces, subtle `#1E1E26` borders, `Inter` + `JetBrains Mono` typography, `github-dark` syntax highlighting, and a clean monochrome light-mode toggle.
- **4 One-Line Accent Presets:** Swap `--brand-accent` in `custom.css` (or pass `--accent` to `init_project.py`) between **Ice Cyan** (`#38BDF8`), **NVIDIA Green** (`#76B900`), **Monochrome Silver** (`#E4E4E7`), and **Electric Violet** (`#A78BFA`).
- **Mobile & Tablet Ready:** Slide-over primary navigation drawer (`< 960px`) and right-hand "On This Page" TOC drawer (`< 1200px`) with close buttons, blurred backdrop dismiss, automatic horizontal table scroll wrappers, and zero horizontal overflow on phone viewports.
- **Obsidian Mermaid Diagrams:** Native `sphinxcontrib-mermaid` diagrams styled with dark `#0E0E15` rounded cards, accent borders/arrowheads, pill-bordered edge labels, and fullscreen zoom—with `pydata-sphinx-theme`'s dark invert filter disabled.
- **Full Sphinx Book Theme Content Blocks** *(see `docs/source/usage/components.md` for live examples)*:
  - Semantic **Admonitions** (`note`, `tip`, `important`, `warning`, `danger`)
  - **Global Synced Platform Tabs** (`Linux` / `macOS` / `Windows` via `:sync-group: platform`—pick your OS once and every command across the entire site switches and persists in `localStorage`, plus supports `?platform=windows` / `?platform=macos` deep links)
  - **Collapsible Dropdowns & Toggle Buttons** (`{dropdown}`, `:class: dropdown`, and `sphinx-togglebutton` `{toggle}`)
  - **Hover Cards, Responsive Grids, Translucent Dark Badges, Buttons & `{kbd}` Shortcuts**
  - **Tufte Margin Notes (`{margin}`), Boxed Sidebars (`{sidebar}`), Epigraphs (`{epigraph}`), and `:class: full-width` Callouts**
  - **Live Python API Autodoc** wired directly to `src/rapidprototyper/` (`docs/source/api/index.md`)

---

## Local Documentation Preview & GitHub Pages

### Option A: Local Python Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r docker/requirements.txt

# Strict zero-warning static build
sphinx-build -b html -E -a -W --keep-going docs docs/_build/html

# Live auto-reloading preview at http://localhost:8000
sphinx-autobuild docs docs/_build/html --port 8000
```

### Option B: Docker Compose

```bash
cd docker
docker compose up --build
```

### Automatic GitHub Pages Deployment

Pushing to `main` triggers [.github/workflows/documentation.yml](.github/workflows/documentation.yml), which verifies the build on pull requests and publishes `docs/_build/html` to the `gh-pages` branch on pushes to `main`.

Enable hosting once in GitHub under **Settings → Pages → Build and deployment → Deploy from a branch → `gh-pages` / `/ (root)`**.

---

## AI Agent Onboarding

Read **[AGENTS.md](AGENTS.md)** first when using a coding agent (Antigravity, Claude Code, Codex, Cursor, or Perplexity Portable Computer) to populate a newly instantiated repository. It documents:

- The 1-command `init_project.py` hydration protocol and sentinel placeholders,
- Where to implement source modules, dual sim/hardware drivers, tests, and optional agent `SKILL.md` bundles,
- Theme/Sphinx conventions (including Mermaid edge-label quoting and `sphinx-design` card syntax),
- Mandatory verification commands before committing.

---

## Repository Structure

```text
.
├── AGENTS.md                           # AI agent onboarding & population guide
├── README.md                           # Project landing page (this file)
├── LICENSE                             # Apache 2.0 license
├── VERSION                             # SemVer string read automatically by docs/conf.py
├── pyproject.toml                      # Python package metadata, deps & CLI entrypoint
├── .env.example                        # Local hardware endpoints/secrets template
├── .github/workflows/documentation.yml # PR build check + main -> gh-pages deploy
├── docker/                             # requirements.txt, Dockerfile.docs, docker-compose.yml
├── scripts/
│   ├── init_project.py                 # 1-command template hydrator
│   ├── install.sh                      # 1-command local virtual environment setup
│   └── smoke_test.sh                   # Zero-hardware CLI & safety-gate smoke test
├── src/rapidprototyper/                    # Core Python package, compact JSON CLI & sim/hardware drivers
├── skills/rapidprototyper/SKILL.md       # Optional local AI harness skill template
├── brief/one_page_brief.md             # Optional 1-page executive/hackathon brief template
├── tests/test_smoke.py                 # Pytest smoke suite
└── docs/
    ├── conf.py                         # Dark-default Sphinx Book config + autodoc + Mermaid
    ├── index.md                        # Standalone project homepage (Hero, Capabilities, Mermaid)
    └── source/
        ├── _static/css/custom.css      # Pure-black Obsidian theme, drawers, UI blocks & Mermaid CSS
        ├── _static/js/responsive-nav.js # Mobile/tablet slide-over drawers & table scroll wrapper
        ├── _static/images/logo.svg     # Geometric dark brand mark & favicon
        ├── overview/                   # Problem statement, benchmarks, architecture & changelog
        ├── getting_started/            # Multi-OS installation, quickstart & troubleshooting
        ├── usage/                      # CLI reference, examples & Obsidian UI Components showcase
        ├── api/                        # Auto-generated Python API docs (`src/rapidprototyper`)
        └── references/                 # BibTeX citation & licenses
```

---

## License & Citation

Released under the [Apache License 2.0](LICENSE). Third-party documentation theme licenses are archived under [docs/licenses](docs/licenses).

```bibtex
@misc{adeshara2026rapidprototyper,
  author = {Trushant Adeshara},
  title  = {RapidPrototyper},
  year   = {2026},
  url    = {https://github.com/trushant05/rapidprototyper}
}
```
