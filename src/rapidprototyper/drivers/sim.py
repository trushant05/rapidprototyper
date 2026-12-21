"""Deterministic zero-hardware simulation/replay driver (default for reproducibility)."""

from __future__ import annotations


def probe() -> dict:
    """Return simulated backend readiness metrics."""
    return {
        "status": "ok",
        "summary": "Zero-hardware simulation driver ready.",
        "metrics": {"backend": "sim", "cloud_credits_used": 0},
    }


def execute() -> dict:
    """Execute a deterministic simulated run."""
    return {
        "status": "ok",
        "summary": "Completed placeholder workflow in --mode sim.",
        "metrics": {"backend": "sim", "elapsed_ms": 12, "cloud_credits_used": 0},
    }
