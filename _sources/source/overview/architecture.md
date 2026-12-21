# Architecture

## System Diagram

```{mermaid}
flowchart TD
    USER[Operator or AI Agent Harness] --> SKILL[skills/project-skill/SKILL.md]
    SKILL --> CLI[project-cli<br/>src/project_pkg/cli.py]
    CLI --> CORE[Core Orchestrator<br/>src/project_pkg/core.py]
    CORE -->|"--mode sim"| SIM[Simulation Driver<br/>src/project_pkg/drivers/sim.py]
    CORE -->|"--mode hardware --confirm"| HW[Hardware Driver<br/>src/project_pkg/drivers/hardware.py]
    SIM --> RESULT[RunResult JSON + Artifacts]
    HW --> RESULT
```

## Module Responsibilities

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **CLI Layer** | `src/project_pkg/cli.py` | Argument parsing, subcommands, and compact JSON emission. |
| **Core Workflow** | `src/project_pkg/core.py` | Domain orchestration, validation, and `--confirm` safety gates. |
| **Sim Driver** | `src/project_pkg/drivers/sim.py` | Zero-hardware digital twin or deterministic replay backend. |
| **Hardware Driver** | `src/project_pkg/drivers/hardware.py` | Real device / SDK / LAN / sensor integration. |
| **Agent Skill** | `skills/project-skill/SKILL.md` | Optional instructions for local AI harnesses (e.g., Perplexity Portable Computer). |
