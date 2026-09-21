from __future__ import annotations

from .virtual_office_os import OfficeTask, OfficeWorker, VirtualOfficeOS
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    os = VirtualOfficeOS()
    os.register(OfficeWorker('agent-analyst', 'agent', {'analysis'}, 2))
    os.register(OfficeWorker('human-lead', 'human', {'analysis'}, 5))
    task = OfficeTask('t1', 'analyze operational evidence', 'analysis', 1, ['synthetic baseline'])
    selected = os.route(task)
    handoff = os.handoff(task, selected or 'agent-analyst', 'human-lead', ['evidence cited', 'decision recorded'])
    return {'selected': selected, 'handoff': asdict(handoff)}

def main() -> None:
    import json
    payload = run_with_evidence('virtual-office-os', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
