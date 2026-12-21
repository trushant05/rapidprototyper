"""RapidPrototyper — voice-driven, air-gapped CAD, DFM auto-repair, and Bambu P2S orchestration."""

from __future__ import annotations

from rapidprototyper.core import (
    RunResult,
    converse_and_build,
    dispatch_print,
    execute_workflow,
    generate_part,
    get_status,
    run_auto_repair,
    run_dfm_check,
    run_slice,
    watch_print,
)

__version__ = "0.1.0"

__all__ = [
    "RunResult",
    "__version__",
    "converse_and_build",
    "dispatch_print",
    "execute_workflow",
    "generate_part",
    "get_status",
    "run_auto_repair",
    "run_dfm_check",
    "run_slice",
    "watch_print",
]
