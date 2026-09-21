from __future__ import annotations

from .multimodal_rag import PageElement, evidence_pack

from .project_runtime import run_with_evidence

def demo():
    elements = [PageElement('p1-text', 1, 'text', 'Agent evaluation results and methodology'), PageElement('p2-table', 2, 'table', 'p95 latency 180 ms', ('latency', 'metrics'))]
    return evidence_pack('latency metrics', elements)

def main() -> None:
    import json
    payload = run_with_evidence('multimodal-rag', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
