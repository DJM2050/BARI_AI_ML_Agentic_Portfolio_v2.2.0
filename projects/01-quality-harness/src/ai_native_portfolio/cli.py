from __future__ import annotations

from .quality_harness import QualityProblem, choose_problem, measure_query_improvement
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    problems = [QualityProblem('repeated-query', 5, 3, 5, 'Profile flow queries the same user twice'), QualityProblem('missing-validation', 4, 3, 2, 'Input validation is inconsistent'), QualityProblem('unclear-naming', 2, 4, 1, 'A helper is hard to understand')]
    selected = choose_problem(problems)
    signals, record = measure_query_improvement()
    return {'selected': selected.name, 'priority': selected.priority, 'signals': [s.to_dict() for s in signals], 'decision': asdict(record)}

def main() -> None:
    import json
    payload = run_with_evidence('quality-harness', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
