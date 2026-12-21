# Architecture

## System Diagram

```{mermaid}
flowchart TD
    USER[Operator or AI Agent Harness] --> SKILL[skills/rapidprototyper/SKILL.md]
    SKILL --> CLI[rapidproto<br/>src/rapidprototyper/cli.py]
    CLI --> CORE[Core Orchestrator<br/>src/rapidprototyper/core.py]
    CORE -->|"--mode sim"| SIM[Simulation Driver<br/>src/rapidprototyper/drivers/sim.py]
    CORE -->|"--mode hardware --confirm"| HW[Hardware Driver<br/>src/rapidprototyper/drivers/hardware.py]
    SIM --> RESULT[RunResult JSON + Artifacts]
    HW --> RESULT
```

## Module Responsibilities

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| **CLI Layer** | `src/rapidprototyper/cli.py` | Argument parsing, subcommands, and compact JSON emission. |
| **Core Workflow** | `src/rapidprototyper/core.py` | Domain orchestration, validation, and `--confirm` safety gates. |
| **Sim Driver** | `src/rapidprototyper/drivers/sim.py` | Zero-hardware digital twin or deterministic replay backend. |
| **Hardware Driver** | `src/rapidprototyper/drivers/hardware.py` | Real device / SDK / LAN / sensor integration. |
| **Agent Skill** | `skills/rapidprototyper/SKILL.md` | Optional instructions for local AI harnesses (e.g., Perplexity Portable Computer). |
