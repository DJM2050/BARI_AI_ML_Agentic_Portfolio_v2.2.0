from __future__ import annotations

from .inference_optimizer import Backend, InferenceRequest, plan as inference_plan

from .project_runtime import run_with_evidence

def demo():
    backends = [Backend('small-int8', 0.82, 140, 0.001, 8192, True, 'int8'), Backend('large-fp16', 0.96, 420, 0.008, 32768, True, 'fp16')]
    return inference_plan(backends, InferenceRequest(1200, 300, 0.8, 300, 0.01, True)).to_dict()

def main() -> None:
    import json
    payload = run_with_evidence('inference-optimizer', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
