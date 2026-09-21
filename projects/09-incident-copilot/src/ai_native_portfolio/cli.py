from __future__ import annotations

from .incident_copilot import Evidence, investigate
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    return {'hypotheses': [asdict(h) for h in investigate([Evidence('deploy', 'deploy', 'recent'), Evidence('logs', 'errors', 'spike')])]}

def main() -> None:
    import json
    payload = run_with_evidence('incident-copilot', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
