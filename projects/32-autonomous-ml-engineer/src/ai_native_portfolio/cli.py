from __future__ import annotations

from .autonomous_ml_engineer import run_model_search

from .project_runtime import run_with_evidence

def demo():
    xs = list(range(12))
    ys = [2 * x + 1 for x in xs]
    return run_model_search(xs, ys)

def main() -> None:
    import json
    payload = run_with_evidence('autonomous-ml-engineer', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
