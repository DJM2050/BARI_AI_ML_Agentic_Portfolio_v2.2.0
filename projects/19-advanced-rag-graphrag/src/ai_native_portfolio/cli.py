from __future__ import annotations

from .advanced_rag import Document, context_pack

from .project_runtime import run_with_evidence

def demo():
    docs = [Document('adr-1', 'Agent evaluation requires deterministic graders and regression tests', ('agents', 'evals')), Document('ops-1', 'Tool execution uses sandbox and policy controls', ('tools', 'security'))]
    return context_pack('agent eval regression', docs, {'ops-1': {'adr-1'}})

def main() -> None:
    import json
    payload = run_with_evidence('advanced-rag', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
