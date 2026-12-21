"""Smoke tests for RapidPrototyper."""

from __future__ import annotations

from rapidprototyper.core import execute_workflow, get_status


def test_sim_status_ok() -> None:
    res = get_status(mode="sim")
    assert res.status == "ok"
    assert res.mode == "sim"


def test_sim_run_ok() -> None:
    res = execute_workflow(mode="sim")
    assert res.status == "ok"


def test_hardware_requires_confirm() -> None:
    res = execute_workflow(mode="hardware", confirm=False)
    assert res.status == "blocked"
