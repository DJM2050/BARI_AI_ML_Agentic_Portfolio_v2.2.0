from __future__ import annotations

from .distillation_lab import TeacherSignal, select_informative, route_by_confidence, compression_report

from .project_runtime import run_with_evidence

def demo():
    signals = [TeacherSignal('easy', {'yes': 0.99, 'no': 0.01}), TeacherSignal('hard', {'yes': 0.52, 'no': 0.48})]
    return {'informative': [x.example_id for x in select_informative(signals, 1)], 'routing': route_by_confidence({'yes': 0.62, 'no': 0.38}), 'compression': compression_report(70, 7, 0.91, 0.87)}

def main() -> None:
    import json
    payload = run_with_evidence('distillation-lab', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
