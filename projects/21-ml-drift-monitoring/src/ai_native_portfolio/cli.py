from __future__ import annotations

from .ml_drift import detect_numeric_drift

from .project_runtime import run_with_evidence

def demo():
    return detect_numeric_drift([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]).to_dict()

def main() -> None:
    import json
    payload = run_with_evidence('ml-drift', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
