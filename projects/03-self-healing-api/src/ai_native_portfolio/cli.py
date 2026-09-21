from __future__ import annotations

from .self_healing import ServiceSignal, diagnose
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    return asdict(diagnose(ServiceSignal(0.25, 800, True, 0)))

def main() -> None:
    import json
    payload = run_with_evidence('self-healing', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
