from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from ai_native_portfolio.project_runtime import run_with_evidence


def test_runtime_evidence_contract():
    result = run_with_evidence("contract-test", lambda: {"ok": True})
    assert result["status"] == "passed"
    assert result["result"] == {"ok": True}
    assert result["duration_ms"] >= 0
    assert len(result["run_id"]) == 12


def test_standalone_cli_executes():
    proc = subprocess.run(
        [sys.executable, "-m", "ai_native_portfolio"],
        cwd=Path(__file__).resolve().parents[1],
        env={**__import__('os').environ, "PYTHONPATH": "src"},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "passed"
