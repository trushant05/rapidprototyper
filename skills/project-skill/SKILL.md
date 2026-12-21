---
name: project-slug
description: Short one-sentence description of what this standalone project builds and solves.
---

# Project Name — Agent Skill

## Goal
Run the **Project Name** workflow locally with compact, deterministic CLI calls and explicit safety checks before touching physical hardware.

## Local CLI Commands

1. Check readiness (read-only):
   ```bash
   project-cli status --mode sim
   ```
2. Run zero-hardware verification:
   ```bash
   project-cli run --mode sim
   ```
3. Run against physical hardware (**requires explicit user confirmation**):
   ```bash
   project-cli run --mode hardware --confirm
   ```

## Safety Rules
- Always verify in `--mode sim` before proposing a `--mode hardware` run.
- Never pass `--confirm` without showing the dry-run plan to the user first.
- Keep all telemetry, CAD, and logs local.
