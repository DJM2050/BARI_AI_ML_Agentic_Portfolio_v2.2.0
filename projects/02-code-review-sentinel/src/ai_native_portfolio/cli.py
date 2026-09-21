from __future__ import annotations

from dataclasses import asdict
from .code_review_sentinel import review_python, risk_score

from .project_runtime import run_with_evidence

def demo():
    findings = review_python('def f(x):\n    try:\n        return eval(x)\n    except:\n        return None\n')
    return {'findings': [asdict(f) for f in findings], 'risk_score': risk_score(findings)}

def main() -> None:
    import json
    payload = run_with_evidence('code-review-sentinel', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
