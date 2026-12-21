---
name: rapidprototyper
description: Voice-driven, air-gapped parametric CAD, DFM auto-repair, mobile 3D studio, and LAN Bambu Lab P2S orchestration on Dell Pro Precision GB10.
---

# RapidPrototyper — Agent Skill

## Goal
Run the **RapidPrototyper** workflow locally with compact, deterministic CLI calls and explicit safety checks before touching physical hardware.

## Local CLI Commands

1. Check readiness (read-only):
   ```bash
   rapidproto status --mode sim
   ```
2. Run zero-hardware verification:
   ```bash
   rapidproto run --mode sim
   ```
3. Run against physical hardware (**requires explicit user confirmation**):
   ```bash
   rapidproto run --mode hardware --confirm
   ```

## Safety Rules
- Always verify in `--mode sim` before proposing a `--mode hardware` run.
- Never pass `--confirm` without showing the dry-run plan to the user first.
- Keep all telemetry, CAD, and logs local.
