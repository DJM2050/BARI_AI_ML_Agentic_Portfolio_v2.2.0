from __future__ import annotations

from .harness_engineering import TaskSpec, AgentRun, grade_run

from .project_runtime import run_with_evidence

def demo():
    spec = TaskSpec('task-1', 'improve one flow', ('diff', 'tests', 'decision-record'), max_steps=8, max_cost=0.1)
    run = AgentRun('task-1', ('diff', 'tests', 'decision-record'), True, 5, 850, 0.04)
    return grade_run(spec, run).to_dict()

def main() -> None:
    import json
    payload = run_with_evidence('harness-engineering', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
