"""Physical hardware driver placeholder — replace with real device SDK integration."""

from __future__ import annotations

import os


def probe() -> dict:
    """Check whether required hardware environment variables are configured."""
    host = os.environ.get("DEVICE_HOST", "")
    if not host:
        return {
            "status": "not_configured",
            "summary": "Set DEVICE_HOST in .env before running in --mode hardware.",
            "metrics": {"backend": "hardware"},
        }
    return {
        "status": "ok",
        "summary": f"Hardware target configured at {host}.",
        "metrics": {"backend": "hardware", "host": host},
    }


def execute() -> dict:
    """Replace this stub with guarded hardware execution logic."""
    return {
        "status": "ok",
        "summary": "Hardware driver placeholder executed (implement real SDK call here).",
        "metrics": {"backend": "hardware", "cloud_credits_used": 0},
    }
