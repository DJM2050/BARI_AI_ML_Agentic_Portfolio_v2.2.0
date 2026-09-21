from __future__ import annotations

from pathlib import Path
from .secure_tool_gateway import PolicyEngine, ToolGateway
from .models import EvalCase, Risk, ToolRequest
from dataclasses import asdict

from .project_runtime import run_with_evidence

def demo():
    workspace = Path.cwd()
    gateway = ToolGateway(PolicyEngine(workspace))
    decision = gateway.policy.authorize(ToolRequest('file.read', {'path': 'README.md'}, risk=Risk.LOW))
    return asdict(decision)

def main() -> None:
    import json
    payload = run_with_evidence('secure-tool-gateway', demo)
    print(json.dumps(payload, indent=2, default=str))

if __name__ == "__main__":
    main()
