from __future__ import annotations

from dataclasses import asdict
from .legacy_refactor import find_duplicate_functions

from .project_runtime import run_with_evidence

def demo():
    source = 'def a(x):\n    return x + 1\n\ndef b(x):\n    return x + 1\n'
    return {'candidates': [asdict(c) for c in find_duplicate_functions(source)]}

def main() -> None:
    import json
    payload = run_with_evidence('legacy-refactor', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
