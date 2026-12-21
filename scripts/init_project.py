#!/usr/bin/env python3
"""Hydrate this standalone Sphinx Book project template in one command.

Example:
    python3 scripts/init_project.py \
        --name "LocalBART" \
        --slug "local-bart" \
        --pkg "local_bart" \
        --cli "bart-cli" \
        --tagline "Air-gapped self-healing robot policy studio." \
        --accent nvidia
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SENTINEL_NAME = "Project Name"
SENTINEL_SLUG = "project-slug"
SENTINEL_PKG = "project_pkg"
SENTINEL_CLI = "project-cli"
SENTINEL_SKILL = "project-skill"
SENTINEL_USER = "trushant05"
SENTINEL_AUTHOR = "Trushant Adeshara"
SENTINEL_TAGLINE = (
    "Short one-sentence description of what this standalone project builds and solves."
)

ACCENT_PRESETS: dict[str, tuple[str, str, str, str]] = {
    "cyan": ("#38bdf8", "#7dd3fc", "rgba(56, 189, 248, 0.12)", "rgba(56, 189, 248, 0.35)"),
    "nvidia": ("#76b900", "#92d400", "rgba(118, 185, 0, 0.14)", "rgba(118, 185, 0, 0.40)"),
    "silver": ("#e4e4e7", "#ffffff", "rgba(228, 228, 231, 0.10)", "rgba(228, 228, 231, 0.32)"),
    "violet": ("#a78bfa", "#c4b5fd", "rgba(167, 139, 250, 0.12)", "rgba(167, 139, 250, 0.38)"),
}

SKIP_DIRS = {".git", ".venv", "venv", "_build", "__pycache__", ".pytest_cache"}
TEXT_SUFFIXES = {".md", ".rst", ".py", ".toml", ".sh", ".yml", ".yaml", ".css", ".txt", ".bib", ".svg"}


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not slug:
        raise ValueError(f"Could not derive a valid slug from '{name}'. Pass --slug explicitly.")
    return slug


def validate_slug(slug: str) -> str:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError(f"Invalid slug '{slug}'. Use lowercase letters, digits, and hyphens.")
    return slug


def validate_pkg(pkg: str) -> str:
    if not re.fullmatch(r"[a-z][a-z0-9_]*", pkg):
        raise ValueError(f"Invalid Python package name '{pkg}'. Use snake_case identifier.")
    return pkg


def iter_target_files() -> list[Path]:
    self_path = Path(__file__).resolve()
    files: list[Path] = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        if path.resolve() == self_path:
            continue
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.suffix in TEXT_SUFFIXES or path.name in {"VERSION", ".env.example"}:
            files.append(path)
    return files


def apply_accent(css_path: Path, accent: str, dry_run: bool) -> bool:
    if accent not in ACCENT_PRESETS or not css_path.exists():
        return False
    primary, hover, soft, border = ACCENT_PRESETS[accent]
    text = css_path.read_text(encoding="utf-8")
    updated = re.sub(r"(--brand-accent:\s*)[^;]+;", rf"\g<1>{primary};", text, count=1)
    updated = re.sub(r"(--brand-accent-hover:\s*)[^;]+;", rf"\g<1>{hover};", updated, count=1)
    updated = re.sub(r"(--brand-accent-soft:\s*)[^;]+;", rf"\g<1>{soft};", updated, count=1)
    updated = re.sub(r"(--brand-accent-border:\s*)[^;]+;", rf"\g<1>{border};", updated, count=1)
    if updated != text:
        if not dry_run:
            css_path.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Hydrate standalone Sphinx Book template placeholders across the repository."
    )
    parser.add_argument("--name", required=True, help="Project display name (e.g. 'LocalBART')")
    parser.add_argument("--slug", default="", help="Repo/distribution slug (default: slugified --name)")
    parser.add_argument("--pkg", default="", help="Python package name under src/ (default: snake_case slug)")
    parser.add_argument("--cli", default="", help="CLI command name (default: <slug>-cli)")
    parser.add_argument("--tagline", default="", help="One-sentence project description")
    parser.add_argument("--github-user", default=SENTINEL_USER, help="GitHub username or org")
    parser.add_argument("--author", default=SENTINEL_AUTHOR, help="Author name")
    parser.add_argument(
        "--accent",
        choices=tuple(ACCENT_PRESETS.keys()),
        default="cyan",
        help="Dark-theme accent preset",
    )
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing files")
    args = parser.parse_args()

    slug = validate_slug(args.slug or slugify(args.name))
    pkg = validate_pkg(args.pkg or slug.replace("-", "_"))
    cli = validate_slug(args.cli or f"{slug}-cli")
    tagline = args.tagline.strip() or SENTINEL_TAGLINE

    replacements: list[tuple[str, str]] = [
        (SENTINEL_TAGLINE, tagline),
        (SENTINEL_NAME, args.name),
        (SENTINEL_SLUG, slug),
        (SENTINEL_PKG, pkg),
        (SENTINEL_CLI, cli),
        (SENTINEL_SKILL, slug),
        ("projectslug", pkg.replace("_", "")),
    ]
    if args.github_user != SENTINEL_USER:
        replacements.append((SENTINEL_USER, args.github_user))
    if args.author != SENTINEL_AUTHOR:
        replacements.append((SENTINEL_AUTHOR, args.author))

    changed_files: list[str] = []
    for file_path in iter_target_files():
        original = file_path.read_text(encoding="utf-8")
        updated = original
        for old, new in replacements:
            updated = updated.replace(old, new)
        if updated != original:
            changed_files.append(str(file_path.relative_to(ROOT)))
            if not args.dry_run:
                file_path.write_text(updated, encoding="utf-8")

    css_path = ROOT / "docs" / "source" / "_static" / "css" / "custom.css"
    if apply_accent(css_path, args.accent, args.dry_run):
        rel_css = str(css_path.relative_to(ROOT))
        if rel_css not in changed_files:
            changed_files.append(rel_css)

    # Keep Mermaid diagram border and SVG logo accent in sync with --accent
    primary_hex = ACCENT_PRESETS[args.accent][0]
    if primary_hex.lower() != "#38bdf8":
        for extra_path in (
            ROOT / "docs" / "conf.py",
            ROOT / "docs" / "source" / "_static" / "images" / "logo.svg",
        ):
            if extra_path.exists():
                raw = extra_path.read_text(encoding="utf-8")
                synced = re.sub(r"#38[bB][dD][fF]8", primary_hex, raw)
                if synced != raw:
                    if not args.dry_run:
                        extra_path.write_text(synced, encoding="utf-8")
                    rel_extra = str(extra_path.relative_to(ROOT))
                    if rel_extra not in changed_files:
                        changed_files.append(rel_extra)

    # Rename package and skill directories
    renames: list[tuple[Path, Path]] = [
        (ROOT / "src" / SENTINEL_PKG, ROOT / "src" / pkg),
        (ROOT / "skills" / SENTINEL_SKILL, ROOT / "skills" / slug),
    ]
    performed_renames: list[str] = []
    for src_dir, dst_dir in renames:
        if src_dir.exists() and src_dir != dst_dir:
            if dst_dir.exists():
                print(f"Error: target directory already exists: {dst_dir}", file=sys.stderr)
                return 1
            performed_renames.append(f"{src_dir.relative_to(ROOT)} -> {dst_dir.relative_to(ROOT)}")
            if not args.dry_run:
                shutil.move(str(src_dir), str(dst_dir))

    prefix = "[DRY RUN] " if args.dry_run else ""
    print(f"{prefix}Hydrated template for '{args.name}' ({slug} / {pkg} / {cli}, accent={args.accent})")
    print(f"{prefix}Updated {len(changed_files)} file(s):")
    for rel in changed_files:
        print(f"  - {rel}")
    if performed_renames:
        print(f"{prefix}Renamed directories:")
        for item in performed_renames:
            print(f"  - {item}")

    if not args.dry_run:
        print("\nNext steps:")
        print("  1. Run `bash scripts/smoke_test.sh`")
        print("  2. Rebuild docs: `sphinx-build -b html -E -a -W --keep-going docs docs/_build/html`")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
