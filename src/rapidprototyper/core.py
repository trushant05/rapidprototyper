"""Core domain workflow for RapidPrototyper."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

from rapidprototyper.drivers import hardware, sim

Mode = Literal["sim", "hardware"]


@dataclass(frozen=True)
class RunResult:
    """Structured outcome returned by a workflow execution."""

    project: str
    command: str
    mode: Mode
    status: str
    summary: str
    metrics: dict[str, float | int | str]

    def to_dict(self) -> dict:
        """Serialize the result into a JSON-compatible dictionary."""
        return asdict(self)


def get_status(mode: Mode = "sim") -> RunResult:
    """Check readiness of the selected backend driver."""
    driver = sim if mode == "sim" else hardware
    probe = driver.probe()
    return RunResult(
        project="rapidprototyper",
        command="status",
        mode=mode,
        status=probe["status"],
        summary=probe["summary"],
        metrics=probe["metrics"],
    )


def execute_workflow(mode: Mode = "sim", confirm: bool = False) -> RunResult:
    """Run the primary workflow with a safety confirmation gate for hardware."""
    if mode == "hardware" and not confirm:
        return RunResult(
            project="rapidprototyper",
            command="run",
            mode=mode,
            status="blocked",
            summary="Hardware execution requires --confirm after reviewing the dry-run plan.",
            metrics={"safety_gate": "active"},
        )

    driver = sim if mode == "sim" else hardware
    outcome = driver.execute()
    return RunResult(
        project="rapidprototyper",
        command="run",
        mode=mode,
        status=outcome["status"],
        summary=outcome["summary"],
        metrics=outcome["metrics"],
    )
