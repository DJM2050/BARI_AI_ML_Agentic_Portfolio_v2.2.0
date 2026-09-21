from __future__ import annotations

from .mlops_registry import ExperimentRun, ModelVersion, ModelRegistry

from .project_runtime import run_with_evidence

def demo():
    registry = ModelRegistry()
    run = ExperimentRun('run-1', 'data-a1', 'abc123', {'lr': 0.05}, {'accuracy': 0.94, 'safety': 0.99})
    registry.register(ModelVersion('risk-model', '1.0', run))
    decision = registry.promote('risk-model', '1.0', {'accuracy': 0.9, 'safety': 0.98})
    return {'decision': decision, 'inventory': registry.inventory()}

def main() -> None:
    import json
    payload = run_with_evidence('mlops-registry', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
