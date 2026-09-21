from __future__ import annotations

from .workforce_control_tower import WorkforceControlTower, WorkerProfile, WorkUnit
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    tower = WorkforceControlTower()
    tower.register(WorkerProfile('agent-1', 'agent', {'analysis'}, {'ET'}, {'none'}, 2))
    tower.register(WorkerProfile('human-1', 'human', {'analysis'}, {'ET'}, {'none', 'material_financial'}, 2))
    assignment = tower.assign(WorkUnit('w1', 'analysis', 'ET', 'none'))
    return {'assignment': asdict(assignment), 'utilization': tower.utilization()}

def main() -> None:
    import json
    payload = run_with_evidence('workforce-control-tower', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
