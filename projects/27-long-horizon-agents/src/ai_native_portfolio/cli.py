from __future__ import annotations

from .long_horizon_agent import PlanNode, LongHorizonOrchestrator

from .project_runtime import run_with_evidence

def demo():
    orch = LongHorizonOrchestrator([PlanNode('plan', 'plan'), PlanNode('build', 'build', ('plan',), 1), PlanNode('verify', 'verify', ('build',))])
    return orch.run(lambda node, attempt: f'{node.node_id}:ok')

def main() -> None:
    import json
    payload = run_with_evidence('long-horizon-agent', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
