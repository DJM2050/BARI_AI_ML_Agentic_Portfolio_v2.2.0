from __future__ import annotations

from .financial_ops_os import FinancialCase, FinancialOperationsOS
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    os = FinancialOperationsOS()
    recommendation = os.recommend(FinancialCase('c1', 100, 'ETB', 'ET', 0.2, True))
    return {'recommendation': asdict(recommendation), 'without_approval': os.execute(recommendation, False, True), 'with_approval': os.execute(recommendation, True, True)}

def main() -> None:
    import json
    payload = run_with_evidence('financial-ops-os', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
