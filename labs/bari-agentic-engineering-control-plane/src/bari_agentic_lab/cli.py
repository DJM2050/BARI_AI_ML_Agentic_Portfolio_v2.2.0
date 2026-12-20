from __future__ import annotations

import argparse
import json
from pathlib import Path

from .runtime import AgentControlPlane


def main() -> None:
    parser = argparse.ArgumentParser(description="BARI governed agent engineering lab")
    parser.add_argument("--workspace", default=".bari-agent-workspace")
    parser.add_argument("--objective", default="Prepare a repository improvement proposal")
    parser.add_argument("--approve", default=None, help="Explicit approval reference (minimum 8 characters)")
    args = parser.parse_args()

    runtime = AgentControlPlane(
        Path(args.workspace),
        approval_callback=lambda _proposal: args.approve,
    )
    state = runtime.run(args.objective)
    print(json.dumps({
        "run": json.loads(runtime.to_json(state)),
        "integrity_boundary": "local fixture only; no LLM, shell, GitHub or production access",
    }, indent=2))
