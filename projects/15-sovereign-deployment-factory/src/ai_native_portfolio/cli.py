from __future__ import annotations

from .sovereign_factory import CountryCell, DeploymentRequest, SovereignDeploymentFactory
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    factory = SovereignDeploymentFactory('1.0')
    factory.register_cell(CountryCell('ET', 'ET', {'private-et'}, {'oidc', 'audit'}, {'local-adapter'}))
    return asdict(factory.validate(DeploymentRequest('ET', 'ET', 'private-et', {'oidc', 'audit'}, 'local-adapter')))

def main() -> None:
    import json
    payload = run_with_evidence('sovereign-factory', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
