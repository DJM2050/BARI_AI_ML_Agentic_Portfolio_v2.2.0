from __future__ import annotations

from .models import EvalCase, Risk, ToolRequest
from .eval_lab import run_eval, summarize

from .project_runtime import run_with_evidence

def demo():
    cases = [EvalCase('uppercase', 'ai', 'AI', lambda out, exp: out == exp)]
    return summarize(run_eval(str.upper, cases))

def main() -> None:
    import json
    payload = run_with_evidence('eval-lab', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
