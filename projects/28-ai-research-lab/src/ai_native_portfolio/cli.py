from __future__ import annotations

from .research_agent_lab import EvidenceItem, Hypothesis, synthesize as research_synthesize

from .project_runtime import run_with_evidence

def demo():
    evidence = [EvidenceItem('paper-a', 'agent evals improve deployment reliability', 1, True), EvidenceItem('paper-b', 'agent evals may miss infrastructure noise', -1, True)]
    return research_synthesize(Hypothesis('agent evals improve reliability'), evidence)

def main() -> None:
    import json
    payload = run_with_evidence('research-agent', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
