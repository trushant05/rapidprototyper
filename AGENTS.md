# AGENTS.md — AI Agent Onboarding & Population Guide

This repository was created from the **Standalone Pure-Black Sphinx Book Project Template** (`sphinx_book_theme_template`).
Any coding agent dropped into a newly created copy of this template should follow this file verbatim to hydrate placeholders, implement the standalone project, update the dark-theme documentation site, and pass all verification checks cleanly.

---

## 1. First Action: Hydrate Template Placeholders (1 Command)

Before editing files manually, run the built-in hydrator from the repository root to rename the package, CLI, skill folder, GitHub URLs, Sphinx titles, and optional accent color across the entire repo in one atomic step:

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

- Supported `--accent` presets: `cyan` (default `#38BDF8`), `nvidia` (`#76B900`), `silver` (`#E4E4E7`), `violet` (`#A78BFA`).
- Preview changes first with `--dry-run` if desired.
- Once hydrated, you may delete `scripts/init_project.py` (optional) or keep it untouched.

### Default Sentinel Placeholders (Before Hydration)

| Placeholder Token | Meaning | Typical Replacement |
| :--- | :--- | :--- |
| `RapidPrototyper` | Human-readable title | `"LocalBART"` |
| `rapidprototyper` | GitHub repository name / pip dist name | `"local-bart"` |
| `rapidprototyper` | Importable Python package in `src/` | `"local_bart"` |
| `rapidproto` | Console entrypoint in `pyproject.toml` | `"bart-cli"` |
| `rapidprototyper` | Agent skill directory under `skills/` | `"local-bart"` |
| `trushant05` | GitHub owner username | `"trushant05"` |
| `Voice-driven, air-gapped parametric CAD, DFM auto-repair, mobile 3D studio, and LAN Bambu Lab P2S orchestration on Dell Pro Precision GB10.` | Project tagline | Your 1-sentence value prop |

---

## 2. Repository Map

```text
.
├── AGENTS.md                         # This agent guide (update with project-specific notes after populating)
├── README.md                         # GitHub landing page (install, 60s sim test, docs link, license)
├── pyproject.toml                    # Package metadata, dependencies, and CLI entrypoint
├── VERSION                           # SemVer string read automatically by docs/conf.py
├── LICENSE                           # Apache 2.0 license
├── .env.example                      # Local hardware endpoints / secrets template (never commit `.env`)
├── .github/workflows/documentation.yml # CI docs build on PR + auto-deploy to gh-pages on push to main
├── docker/                           # requirements.txt, Dockerfile.docs, docker-compose.yml for live preview
├── scripts/
│   ├── init_project.py               # 1-command template hydrator
│   ├── install.sh                    # Reproducible 1-command local install
│   └── smoke_test.sh                 # Zero-hardware end-to-end verification
├── src/rapidprototyper/                  # Standalone Python source package (renamed by init_project.py)
│   ├── __init__.py
│   ├── cli.py                        # Compact JSON CLI (human & local-agent friendly)
│   ├── core.py                       # Core logic + hardware safety gate
│   └── drivers/
│       ├── sim.py                    # Default deterministic zero-hardware backend (--mode sim)
│       └── hardware.py               # Real physical device / SDK backend (--mode hardware)
├── skills/rapidprototyper/SKILL.md     # Optional local AI harness skill (e.g., Perplexity Portable Computer)
├── brief/one_page_brief.md           # Optional 1-page executive/hackathon brief template (delete if unused)
├── tests/test_smoke.py               # Pytest suite
└── docs/
    ├── conf.py                       # Pure-black dark-default Sphinx Book config + autodoc wired to `src/`
    ├── index.md                      # Dedicated standalone project docs homepage (Hero + Cards + Mermaid)
    └── source/
        ├── _static/
        │   ├── css/custom.css        # Modern pure-black Obsidian UI theme, mobile drawers & Mermaid SVG styling
        │   ├── js/responsive-nav.js  # Mobile/tablet primary & secondary slide-over drawer + table-scroll handler
        │   ├── images/logo.svg       # Replace with custom project SVG/PNG logo if desired
        │   └── refs.bib              # BibTeX references
        ├── overview/                 # index.md (problem & benchmarks), architecture.md, changelog.md
        ├── getting_started/          # installation.md, quickstart.md, troubleshooting.md
        ├── usage/                    # index.md (CLI/config reference), examples.md
        ├── api/index.md              # Auto-generated autodoc reference for `src/<pkg>`
        └── references/index.md       # Citation & license
```

---

## 3. Step-by-Step Population Checklist for Agents

Follow these steps in order when turning this template into a real project:

1. **Hydrate Metadata:** Run `python3 scripts/init_project.py ...` with the project's real name, slug, package name, CLI name, tagline, and accent color.
2. **Implement Core Code (`src/<pkg>/`):**
   - Put core domain logic in `core.py` (or dedicated submodules) with clean docstrings—`docs/source/api/index.md` renders them automatically via `autodoc`.
   - Keep CLI commands in `cli.py` returning **compact, deterministic JSON** (especially important when driven by local 27B models).
   - Always maintain a working **`--mode sim`** path in `drivers/sim.py` so reviewers and CI can run the project without physical hardware.
   - Always guard mutating **`--mode hardware`** actions behind `--confirm` and load secrets/IPs strictly from environment variables / `.env`.
   - Declare runtime dependencies in `pyproject.toml` and update `scripts/install.sh` + `scripts/smoke_test.sh`.
3. **Update Agent Skill & Brief (If Applicable):**
   - Populate `skills/<slug>/SKILL.md` with exact CLI commands, expected JSON fields, and safety rules—or remove `skills/` if the project is not agent-driven.
   - Populate `brief/one_page_brief.md` if preparing a hackathon/executive brief—or remove `brief/` if unused.
4. **Populate Documentation (`docs/` & `README.md`):**
   - `docs/index.md`: Update the Hero eyebrow/title/subtitle, 3 Key Capabilities cards, 60-second Quickstart commands, and high-level Mermaid system diagram.
   - `docs/source/overview/index.md` & `architecture.md`: Fill in the problem statement, real measured benchmarks table, module responsibilities, and Mermaid dataflow.
   - `docs/source/getting_started/`: Update prerequisites, install steps, `--mode sim` and `--mode hardware` quickstarts, and common troubleshooting items.
   - `docs/source/usage/`: Document every CLI command/flag and include real example JSON outputs or rendered figures stored in `docs/source/_static/images/`.
   - `docs/source/api/index.md`: Add `.. automodule::` entries for any new submodules created under `src/<pkg>/`.
   - `README.md`: Keep synced with the 60-second quickstart, features, and live GitHub Pages docs URL (`https://<github_user>.github.io/<repo_slug>/`).
5. **Remove Unused Optional Folders Safely:** If you delete any `.md` page inside `docs/source/`, also remove its entry from the parent `{toctree}` so Sphinx emits zero broken-reference warnings.

---

## 4. Sphinx & Pure-Black Dark Theme Rules (Read Before Editing Docs)

- **Default Theme:** `docs/conf.py` sets `html_context = {"default_mode": "dark"}` with `custom.css` providing a pure-black `#050505` canvas and `#0B0B0E` surfaces. Keep custom styles using the CSS variables in `docs/source/_static/css/custom.css` so both dark and light modes stay clean.
- **No Deprecated Card Separators:** `sd_card_legacy_separators = False` is enforced. **Never** use `+++` or `^^^` inside `{grid-item-card}`—always nest `:::{card-header}` / `:::{card-footer}` using proper fence nesting:
  ````markdown
  :::::{grid} 1 1 3 3
  :gutter: 3

  ::::{grid-item-card} Card Title
  :class-card: project-card

  Card body text.

  :::{card-footer}
  {bdg-primary}`Tag`
  :::
  ::::

  :::::
  ````
- **Mermaid Diagrams:** Use ```` ```{mermaid} ```` fences; Obsidian dark & monochrome light Mermaid theming is pre-configured via `mermaid_init_config` in `docs/conf.py` plus high-specificity SVG rules in `custom.css` (automatically following `--brand-accent`). Always quote edge labels containing hyphens/flags (e.g., `CORE -->|"--mode sim"| SIM`).
- **UI Component Library:** `sphinx-design` (grids, cards, synced tabs, dropdowns, translucent badges, buttons), `sphinx-togglebutton` (`{toggle}` and `:class: dropdown` admonitions), and native Sphinx Book Theme blocks (`{margin}`, `{sidebar}`, `{epigraph}`, `:class: full-width`) are pre-styled in Obsidian dark mode. Reference `docs/source/usage/components.md` for copy-ready examples.
- **Global Platform-Synced Instructions:** For every OS-specific command block across the docs, use `::::{tab-set}` with `:sync-group: platform` and three tab items (`:sync: linux`, `:sync: macos`, `:sync: windows`). Selecting a platform on any page automatically persists in `localStorage` and updates every command block site-wide.
- **Mobile & Responsive Navigation:** Keep `js/responsive-nav.js` registered in `html_js_files` inside `docs/conf.py`; it ensures the primary navigation drawer and right "On This Page" TOC drawer open smoothly on phones/tablets and collapse cleanly on desktop.
- **Static Assets:** Save images, diagrams, screenshots, and GIFs in `docs/source/_static/images/` and reference them with relative paths or `/_static/images/...`.
- **Autodoc Caveat:** Never put a literal `.. automodule:: nonexistent` inside markdown prose/code examples—Sphinx's `autosummary` scanner parses raw directives even inside fenced code blocks.

---

## 5. Mandatory Verification Commands

Every agent MUST run and pass all three checks before finishing:

```bash
# 1. Zero-hardware CLI & safety-gate smoke test
bash scripts/smoke_test.sh

# 2. Unit tests (if pytest is installed)
PYTHONPATH=src pytest -q

# 3. Strict zero-warning Sphinx HTML build
sphinx-build -b html -E -a -W --keep-going docs docs/_build/html
```

If `sphinx-build` is inside `.venv`, invoke `.venv/bin/sphinx-build ...`. Zero warnings (`-W`) is required before committing or deploying to GitHub Pages.
