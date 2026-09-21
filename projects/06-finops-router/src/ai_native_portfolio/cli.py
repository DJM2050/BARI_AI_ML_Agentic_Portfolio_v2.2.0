from __future__ import annotations

from .finops_router import ModelProfile, RouteRequest, route
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    models = [ModelProfile('fast', 0.8, 150, 0.002), ModelProfile('strong', 0.95, 500, 0.01)]
    return asdict(route(models, RouteRequest(0.75, 300, 2000, 0.01)))

def main() -> None:
    import json
    payload = run_with_evidence('finops-router', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
