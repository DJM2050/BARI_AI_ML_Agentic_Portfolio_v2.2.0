from __future__ import annotations

from .control_plane import ControlPlane, Mission
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    cp = ControlPlane(lambda x: f'artifact:{x}', lambda x: 'artifact' in x, lambda x: len(x) < 100, lambda x: x.startswith('artifact:'))
    return {'traces': [asdict(t) for t in cp.run(Mission('add validation')).traces]}

def main() -> None:
    import json
    payload = run_with_evidence('control-plane', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
